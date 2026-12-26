-- The limited login the agent uses. Anything not granted here is refused.
\getenv app_password APP_DB_PASSWORD
CREATE ROLE helpdesk_app LOGIN PASSWORD :'app_password';

-- Employees: safe columns only. No email, phone or salary.
GRANT SELECT (id, name, department, manager) ON employees TO helpdesk_app;
GRANT SELECT ON leave_balances, it_assets, tickets TO helpdesk_app;

-- Tickets: may add new ones, but not edit or delete any.
GRANT INSERT (employee_id, category, title, description) ON tickets TO helpdesk_app;
GRANT USAGE ON SEQUENCE tickets_id_seq TO helpdesk_app;
