"""Talks to Groq. Every LLM call in the project goes through this file."""
import json
import re
from contextvars import ContextVar
from functools import lru_cache

from groq import APIConnectionError, APIError, Groq, InternalServerError, RateLimitError

from helpdesk.config import BACKUP_MODELS, GROQ_API_KEY


# Which models answered, so the screen can show it. See step() in graph.py.
models_used: ContextVar[list | None] = ContextVar("models_used", default=None)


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
            reply = _ask_one(name, system, user)
            if models_used.get() is not None:
                models_used.get().append(name)
            return reply
        except (RateLimitError, APIConnectionError, InternalServerError) as error:
            problem = error
    raise LLMUnavailable(str(problem))


def ask_guard(model: str, text: str) -> float:
    """How much a text looks like prompt injection, from 0 to 1."""
    try:
        response = _client().chat.completions.create(
            model=model, messages=[{"role": "user", "content": text}])
        return float(response.choices[0].message.content)
    except (APIError, ValueError) as error:
        raise LLMUnavailable(str(error)) from error


def transcribe_audio(models: list[str], audio: bytes, filename: str, hint: str) -> str:
    """Speech to text with Whisper. The hint helps it spell words like VPN and WFH."""
    problem = None
    for model in models:
        try:
            return _client().audio.transcriptions.create(
                model=model, file=(filename, audio), prompt=hint, temperature=0).text
        except APIError as error:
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
