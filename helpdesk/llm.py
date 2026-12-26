"""Talks to Groq. Every LLM call in the project goes through ask_json()."""
import json
import re
from functools import lru_cache

from groq import APIConnectionError, Groq, InternalServerError, RateLimitError

from helpdesk.config import BACKUP_MODELS, GROQ_API_KEY


class LLMUnavailable(Exception):
    """Every model is out of quota or unreachable."""


@lru_cache
def _client() -> Groq:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is empty. Add it to your .env file.")
    # Waits and retries by itself when we send too much in one minute.
    return Groq(api_key=GROQ_API_KEY, max_retries=2, timeout=30)


def _plain_characters(text: str) -> str:
    """The model likes fancy spaces and dashes. Plain ones keep text checks (like PII) reliable."""
    text = re.sub("[\u00a0\u2007\u2009\u202f]", " ", text)
    text = re.sub("[\u2010\u2011]", "-", text)
    return re.sub("[\u200b\u2060\ufeff]", "", text)


def ask_json(model: str, system: str, user: str) -> dict:
    """Send a prompt and get a Python dictionary back. Tries backup models if needed."""
    problem = None
    for name in dict.fromkeys([model, *BACKUP_MODELS]):
        try:
            return _ask_one(name, system, user)
        except (RateLimitError, APIConnectionError, InternalServerError) as error:
            problem = error
    raise LLMUnavailable(str(problem))


def _ask_one(model: str, system: str, user: str) -> dict:
    options = {"reasoning_effort": "low"} if "gpt-oss" in model else {}
    response = _client().chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_object"},
        temperature=0,
        max_completion_tokens=2000,
        **options,
    )
    return json.loads(_plain_characters(response.choices[0].message.content))
