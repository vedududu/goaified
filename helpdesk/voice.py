"""Speech in and speech out.

Voice only wraps the agent: audio -> text -> the same agent and guardrails as typing -> audio.
Default: Groq Whisper listens, Microsoft Edge voices speak (free, no key).
If SARVAM_API_KEY is set, Sarvam is tried first and the defaults are the backup.
"""
import base64
import io
import logging
import re
import wave

import edge_tts
import httpx
import numpy as np

from helpdesk import config
from helpdesk.llm import LLMUnavailable, transcribe_audio

MAX_SECONDS = 60
SILENCE_LEVEL = 60  # average loudness of a recording, out of 32768
HINT = ("An employee, such as E101, E102 or E110, asks the HR and IT helpdesk about leave, WFH, VPN, laptop, "
        "reimbursement or password.")


class VoiceError(Exception):
    """Has a message that can be shown to the employee."""


# ---------- speech to text ----------

def _check_recording(audio: bytes) -> None:
    """Whisper invents words when it hears silence, so quiet recordings are stopped here."""
    try:
        with wave.open(io.BytesIO(audio)) as recording:
            seconds = recording.getnframes() / recording.getframerate()
            is_16_bit = recording.getsampwidth() == 2
            samples = np.frombuffer(recording.readframes(recording.getnframes()), dtype=np.int16) if is_16_bit else None
    except (wave.Error, EOFError):
        return  # not a WAV file; let the speech service decide
    if seconds > MAX_SECONDS:
        raise VoiceError(f"That recording is too long. Please keep it under {MAX_SECONDS} seconds.")
    if seconds < 0.3 or (samples is not None and np.sqrt(np.mean(samples.astype(float) ** 2)) < SILENCE_LEVEL):
        raise VoiceError("I couldn't hear anything. Please check your microphone and try again.")


def _sarvam(path: str, **request) -> dict:
    response = httpx.post(f"https://api.sarvam.ai/{path}", timeout=30,
                          headers={"api-subscription-key": config.SARVAM_API_KEY}, **request)
    response.raise_for_status()
    return response.json()


_NUMBERS = {word: n for n, word in enumerate("one two three four five six seven eight nine ten".split(), 1)}
_SPOKEN_ID = re.compile(r"\b(?:he|e|ee|emp)[ ,.-]+(?:(?:one|a) hundred(?: and)? (?P<rest>one|two|three|four|five|six|seven|eight|nine|ten)"
                        r"|one[ -](?P<ten>ten)|one[ -](?:zero|oh|o)[ -](?P<last>one|two|three|four|five|six|seven|eight|nine)"
                        r"|(?P<number>1[01]\d))\b", re.I)


def tidy_ids(text: str) -> str:
    """Speech-to-text can write E102 as "he one hundred and two". This turns it back into E102."""
    text = re.sub(r"\bE ?100 and (?:to|too|two)\b", "E102", text, flags=re.I)
    text = re.sub(r"\bE ?1 (?:or|o|oh) ([1-9])\b", r"E10\1", text, flags=re.I)

    def fix(found: re.Match) -> str:
        if found["number"]:
            return "E" + found["number"]
        word = found["rest"] or found["ten"] or found["last"]
        return f"E{100 + _NUMBERS[word.lower()]}"
    return _SPOKEN_ID.sub(fix, text)


def speech_to_text(audio: bytes, filename: str = "question.wav") -> str:
    _check_recording(audio)
    text = ""
    if config.SARVAM_API_KEY:
        try:
            text = _sarvam("speech-to-text", files={"file": (filename, audio)},
                           data={"model": "saaras:v4", "mode": "codemix", "language_code": "unknown"})["transcript"]
        except (httpx.HTTPError, KeyError, ValueError) as error:
            logging.warning("Sarvam speech-to-text failed, using Whisper: %s", error)
    if not text.strip():
        try:
            text = transcribe_audio(config.SPEECH_MODELS, audio, filename, HINT)
        except LLMUnavailable as error:
            raise VoiceError("I can't listen right now. Please type your question instead.") from error
    text = text.strip()
    if not re.search(r"\w", text) or text.rstrip(".") == HINT.rstrip("."):
        raise VoiceError("I couldn't make out any words. Please try again.")
    return tidy_ids(text)


# ---------- text to speech ----------

def speakable(text: str) -> str:
    """Tidy an answer so it sounds natural: no [1] markers, '#12' becomes 'number 12'."""
    text = re.sub(r"\s*\[\d+\]", "", text)
    text = re.sub(r"#(\d)", r"number \1", text)
    text = re.sub(r"(?:₹|\bINR|\bRs\.?)\s*(\d[\d,]*)", r"\1 rupees", text)
    return re.sub(r"[*_`\[\]]", " ", text).strip()


def text_to_speech(text: str) -> tuple[bytes, str, list[tuple[str, float]]]:
    """Returns the audio, its type, and when each word starts, in seconds (Sarvam gives no times).

    Only call this with text that passed the output guardrail.
    """
    text = speakable(text)
    if config.SARVAM_API_KEY:
        try:
            reply = _sarvam("text-to-speech", json={"text": text[:2500], "language_code": "en-IN",
                                                    "model": "bulbul:v3", "speaker": "priya"})
            return base64.b64decode(reply["audios"][0]), "audio/wav", []
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as error:
            logging.warning("Sarvam text-to-speech failed, using Edge: %s", error)
    try:
        stream = edge_tts.Communicate(text, config.VOICE_NAME, boundary="WordBoundary",
                                      receive_timeout=20).stream_sync()
        audio, words = b"", []
        for part in stream:
            if part["type"] == "audio":
                audio += part["data"]
            elif part["type"] == "WordBoundary":
                words.append((part["text"], part["offset"] / 10_000_000))
    except Exception as error:  # this free service can fail in many ways; the text answer still shows
        raise VoiceError("I couldn't read this answer aloud, but you can read it above.") from error
    return audio, "audio/mp3", words
