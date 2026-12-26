"""Talks to Groq. Every LLM call in the project goes through ask_json()."""
import json
import re
from functools import lru_cache

from groq import Groq

from helpdesk.config import GROQ_API_KEY


@lru_cache
def _client() -> Groq:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is empty. Add it to your .env file.")
    # Retries by itself when Groq says "too many requests".
    return Groq(api_key=GROQ_API_KEY, max_retries=5, timeout=60)


def _plain_characters(text: str) -> str:
    """The model likes fancy spaces and dashes. Plain ones keep text checks (like PII) reliable."""
    text = re.sub("[\u00a0\u2007\u2009\u202f]", " ", text)
    text = re.sub("[\u2010\u2011]", "-", text)
    return re.sub("[\u200b\u2060\ufeff]", "", text)


def ask_json(model: str, system: str, user: str) -> dict:
    """Send a prompt and get a Python dictionary back."""
    response = _client().chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_object"},
        reasoning_effort="low",
        temperature=0,
        max_completion_tokens=2000,
    )
    return json.loads(_plain_characters(response.choices[0].message.content))
