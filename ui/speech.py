"""Reads an answer aloud while its words change colour in time with the voice."""
import base64
import difflib
import re

import streamlit as st

_player = st.components.v2.component(
    "spoken_answer",
    html='<div class="words"></div><button type="button"></button>',
    css="""
.words { font-size:1rem; line-height:1.55; white-space:pre-wrap; overflow-wrap:anywhere; color:var(--st-text-color); }
.words span { border-radius:5px; transition:color .15s, background-color .15s; }
.words [role=button] { cursor:pointer; text-decoration:underline; text-decoration-color:#FFB450; text-underline-offset:3px; }
.playing span { color:#7F95A8; }
.playing .said { color:#FFC271; }
.playing .now { color:#FFFFFF; background:rgba(255,180,80,.38); box-shadow:0 0 0 2px rgba(255,180,80,.38); }
button { margin-top:.6rem; padding:.3rem .8rem; border:1px solid rgba(160,200,230,.25); border-radius:99px; background:none;
         color:#A9BACA; font:inherit; font-size:.82rem; cursor:pointer; }
button:hover, button:focus-visible { color:#F3F6F9; border-color:#FFB450; outline:none; }
""",
    js="""
export default function ({ data, parentElement }) {
  const box = parentElement.querySelector(".words"), button = parentElement.querySelector("button");
  if (box.audio) return box.stop;  // the page refreshed: leave a playing answer alone

  const spans = data.words.map((word) => {
    const span = document.createElement("span");
    span.textContent = word.trimEnd();  // textContent: the answer can never become HTML
    const page = data.pages[(/\\[(\\d+)\\]/.exec(word) || [])[1]];
    if (page !== undefined) {  // a [1] in the answer opens the handbook at that section
      const open = () => window.dispatchEvent(new CustomEvent("open-policy", { detail: page }));
      Object.assign(span, { role: "button", tabIndex: 0, title: "Open the handbook at this section", onclick: open });
      span.onkeydown = (event) => { if (event.key === "Enter") open(); };
    }
    box.append(span, word.slice(word.trimEnd().length));
    return span;
  });
  const audio = box.audio = new Audio(`data:${data.kind};base64,${data.audio}`);
  let frame = 0;

  // How loud the voice is at each moment, worked out in advance, so the halo can move with it.
  const STEP = 0.04;
  let loudness = [];
  fetch(audio.src).then((r) => r.arrayBuffer()).then((bytes) => new OfflineAudioContext(1, 1, 22050).decodeAudioData(bytes)).then((sound) => {
    const wave = sound.getChannelData(0), size = Math.floor(sound.sampleRate * STEP), levels = [];
    for (let i = 0; i < wave.length; i += size) {
      let sum = 0;
      for (let k = i; k < Math.min(i + size, wave.length); k += 4) sum += wave[k] ** 2;
      levels.push(Math.sqrt(sum));
    }
    const top = Math.max(...levels) || 1;
    loudness = levels.map((level) => level / top);
  }).catch(() => {});
  const message = parentElement.host?.closest('[data-testid="stChatMessage"]');
  const quiet = () => {
    message?.classList.remove("speaking");
    if (window.helpdeskVoice === audio) window.helpdeskLevel = 0;
  };

  // Without exact times from the voice service, spread the words evenly over the recording.
  const total = data.words.join("").length;
  let before = 0;
  const share = data.words.map((word) => { const at = before / total; before += word.length; return at; });
  const startOf = (i) => data.times ? data.times[i] : share[i] * (audio.duration || Infinity);

  const paint = () => {
    let current = -1;
    while (current + 1 < spans.length && startOf(current + 1) <= audio.currentTime) current++;
    spans.forEach((span, i) => { span.className = i < current ? "said" : i === current ? "now" : ""; });
    if (audio.paused) return;
    // If the sound could not be measured, a steady murmur stands in for it.
    window.helpdeskLevel = loudness[Math.floor(audio.currentTime / STEP)] ?? 0.4 + 0.25 * Math.sin(audio.currentTime * 9);
    message?.style.setProperty("--voice", window.helpdeskLevel.toFixed(2));
    frame = requestAnimationFrame(paint);
  };
  const label = () => { button.textContent = audio.paused ? (audio.currentTime && !audio.ended ? "Continue" : "Listen again") : "Pause"; };
  audio.onplay = () => {
    if (window.helpdeskVoice && window.helpdeskVoice !== audio) window.helpdeskVoice.pause();  // one voice at a time
    window.helpdeskVoice = audio;
    box.classList.add("playing"); message?.classList.add("speaking"); label(); cancelAnimationFrame(frame); paint();
  };
  audio.onpause = () => { quiet(); label(); };
  audio.onended = () => { box.classList.remove("playing"); quiet(); label(); };
  button.onclick = () => audio.paused ? audio.play() : audio.pause();
  label();
  if (data.play) audio.play().catch(label);  // some browsers block sound until the first click
  box.stop = () => { audio.pause(); quiet(); cancelAnimationFrame(frame); };
  return box.stop;
}
""")


def word_times(text: str, spoken: list[tuple[str, float]]) -> tuple[list[str], list[float] | None]:
    """Splits the answer into words, and finds the second at which each one is spoken.

    The voice says a tidied version ("[1]" is skipped, "#12" is "number 12"), so the two are lined up first.
    """
    words = re.findall(r"\s*\S+\s*", text)
    if not spoken:
        return words, None
    shown_parts = [(part.lower(), i) for i, word in enumerate(words) for part in re.findall(r"\w+", word)]
    said_parts = [(part.lower(), start) for word, start in spoken for part in re.findall(r"\w+", word)]
    times: list[float | None] = [None] * len(words)
    matcher = difflib.SequenceMatcher(None, [p for p, _ in shown_parts], [p for p, _ in said_parts], autojunk=False)
    for block in matcher.get_matching_blocks():
        for k in range(block.size):
            i = shown_parts[block.a + k][1]
            if times[i] is None:
                times[i] = said_parts[block.b + k][1]
    last = 0.0
    for i, time in enumerate(times):  # a word that isn't spoken lights up with the one before it
        last = times[i] = max(last, time if time is not None else last)
    return words, times


def spoken_answer(text: str, audio: bytes, kind: str, spoken: list[tuple[str, float]], play: bool, key: str,
                  pages: dict[str, int]) -> None:
    """pages: which handbook page each [number] in the answer refers to."""
    words, times = word_times(text, spoken)
    _player(key=key, data={"words": words, "times": times, "kind": kind, "play": play, "pages": pages,
                           "audio": base64.b64encode(audio).decode()})
