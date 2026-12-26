"""Fills a hosted Postgres (such as Neon) with the demo data, and writes the settings the website needs.

python scripts/setup_cloud_db.py

Paste the database's admin connection string when asked. It is not saved anywhere. The website only
gets the limited login, whose new random password goes into cloud_secrets.toml (git ignores that file).
"""
import getpass
import secrets
import sys
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from helpdesk import config  # noqa: E402

OUTPUT = ROOT / "cloud_secrets.toml"


def set_up(admin_url: str, password: str) -> None:
    """Runs the same three files as Docker does. If anything fails, nothing is changed."""
    with psycopg.connect(admin_url, connect_timeout=20) as db:
        for name in ("01_schema.sql", "02_seed.sql"):
            db.execute((ROOT / "db" / name).read_text(encoding="utf-8"))
        # 03 is written for psql, which fills in the password itself. Here Python does that.
        role = (ROOT / "db" / "03_app_role.sql").read_text(encoding="utf-8")
        role = "\n".join(line for line in role.splitlines() if not line.startswith("\\getenv"))
        db.execute(role.replace(":'app_password'", sql.Literal(password).as_string(db)))


def main() -> None:
    admin_url = getpass.getpass("Paste the connection string (it stays invisible), then press Enter: ").strip().strip("'\"")
    if "://" not in admin_url:
        sys.exit("That doesn't look like a connection string. It should start with postgresql://")
    where = conninfo_to_dict(admin_url)
    password = secrets.token_urlsafe(24)
    try:
        set_up(admin_url, password)
    except (psycopg.errors.DuplicateTable, psycopg.errors.DuplicateObject):
        sys.exit("This database is already set up. Nothing was changed.")
    except psycopg.Error as error:
        sys.exit(f"The database could not be set up, and nothing was changed: {error}")
    settings = {"GROQ_API_KEY": config.GROQ_API_KEY, "DB_HOST": where["host"], "DB_PORT": str(where.get("port", 5432)),
                "POSTGRES_DB": where["dbname"], "APP_DB_PASSWORD": password, "DB_SSLMODE": "require",
                "VISITOR_LIMIT": str(config.VISITOR_LIMIT), "DAILY_LIMIT": str(config.DAILY_LIMIT)}
    OUTPUT.write_text("".join(f'{name} = "{value}"\n' for name, value in settings.items()), encoding="utf-8")
    print(f"Done. The database is ready, and the website's settings are in {OUTPUT.name}")


if __name__ == "__main__":
    main()
