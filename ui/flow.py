"""The live view: a map of the agent that shows where a question is right now, from the steps it reports."""
from html import escape

# id: (short name, what it does, x, y). The middle row is the shared route; the rows are the three paths.
NODES = {
    "listen": ("Question", "Speech becomes text", 40, 72),
    "safety": ("Safety check", "Looking for tricks to change the rules", 135, 72),
    "route": ("Choose path", "Deciding what kind of question it is", 235, 72),
    "meaning": ("By meaning", "Searching the policies by meaning", 350, 22),
    "words": ("By words", "Searching the policies by exact words", 435, 22),
    "merge": ("Merge", "Merging both lists", 520, 22),
    "rerank": ("Re-rank", "A second model is scoring the best 10 sections", 605, 22),
    "write": ("Write", "Writing the answer from the best sections", 690, 22),
    "records": ("Database", "Reading your records through MCP", 435, 72),
    "write_records": ("Write", "Writing the answer from your records", 605, 72),
    "draft": ("Draft ticket", "Preparing a ticket for you to confirm", 520, 122),
    "privacy": ("Privacy filter", "Hiding personal data", 790, 72),
    "speak": ("Voice", "Turning the answer into speech", 868, 72),
}
FULL_NAMES = {"listen": "Listen", "route": "Choose a path", "meaning": "Search by meaning", "words": "Search by exact words",
              "merge": "Merge both lists", "rerank": "Re-rank (higher score = closer match)", "write": "Write the answer",
              "translate": "Put into plain English", "records": "Ask the database, through MCP",
              "write_records": "Write the answer", "draft": "Draft the ticket", "speak": "Make the voice"}
PATHS = [["meaning", "words", "merge", "rerank", "write"], ["records", "write_records"], ["draft"]]
MARKS = {"done": "✓", "stopped": "!", "failed": "!"}


def _line(start: tuple, end: tuple, look: str) -> str:
    (x1, y1), (x2, y2) = start, end
    bend = (x2 - x1) / 2
    shape = f"M{x1 + 11} {y1} C{x1 + bend} {y1} {x2 - bend} {y2} {x2 - 11} {y2}"
    return _drawn(shape, look)


def _drawn(shape: str, look: str) -> str:
    """Each line is drawn twice: the wire, and the light that travels along it."""
    return f'<g class="wire {look}"><path d="{shape}"/><path class="pulse" pathLength="100" d="{shape}"/></g>'


def _status(steps: dict, finished: bool) -> tuple[str, str]:
    if not steps:
        return "Ready", "Ask something and watch how it is answered"
    running = [i for i, s in steps.items() if s["status"] == "running"]
    if running:
        return FULL_NAMES.get(running[-1], NODES.get(running[-1], ("",))[0]).split(" (")[0], NODES.get(running[-1], ("", "Trying again in plain English"))[1]
    stopped = [i for i, s in steps.items() if s["status"] == "stopped"]
    if stopped:
        return "Stopped early", " · ".join(steps[stopped[0]]["notes"])
    if finished:
        total = sum(s["seconds"] for s in steps.values())
        if not total:
            return "A policy question", "The route it takes, step by step"
        return f"Answered in {total:.1f} s", "Open “How I got this answer” for the details"
    return "Working", "Moving to the next step"


def flow_html(steps: dict, finished: bool = False) -> str:
    """steps: {id: {"status", "notes", "model", "seconds"}} as given by ask_agent."""
    state = {i: steps[i]["status"] if i in steps else "idle" for i in NODES}
    if steps and "listen" not in steps:
        state["listen"] = "done"  # typed: there was nothing to listen to
    used = [path for path in PATHS if any(i in steps for i in path)]
    decided = bool(used) or "privacy" in steps or (finished and bool(steps))
    for path in PATHS:
        if decided and path not in used:
            state.update(dict.fromkeys(path, "off"))

    def line(a: str, b: str) -> str:
        if state[b] == "running":
            look = "active"
        elif state[a] in ("done", "failed") and state[b] in ("done", "failed", "stopped"):
            look = "taken"
        else:
            look = "off" if "off" in (state[a], state[b]) else "idle"
        return _line(NODES[a][2:], NODES[b][2:], look)

    pairs = [("listen", "safety"), ("safety", "route"), ("privacy", "speak")]
    for path in PATHS:
        pairs += zip(["route", *path], [*path, "privacy"])
    lines = "".join(line(a, b) for a, b in pairs)
    if "privacy" in steps and not used:  # blocked or refused: straight to the end, past all three paths
        x = NODES["route" if "route" in steps else "safety"][2]
        lines += _drawn(f"M{x} 84 C{x} 178 790 178 790 84", "refused")

    dots = ""
    for i, (name, _, x, y) in NODES.items():
        notes = "\n".join(steps.get(i, {}).get("notes", []))  # can hold the visitor's own words, so it is escaped
        dots += (f'<g class="dot {state[i]}"><title>{escape(notes or FULL_NAMES.get(i, name))}</title>'
                 f'<circle class="ring" cx="{x}" cy="{y}" r="11"/><circle cx="{x}" cy="{y}" r="11"/>'
                 f'<text class="mark" x="{x}" y="{y + 4}">{MARKS.get(state[i], "")}</text>'
                 f'<text x="{x}" y="{y + 25}">{escape(name)}</text></g>')
    title, words = _status(steps, finished)
    look = "" if finished or not steps else " live"
    return (f'<div class="flow{look}"><div class="status"><b>{escape(title)}</b><span>{escape(words)}</span></div>'
            f'<div class="map"><svg viewBox="0 0 908 160" role="img" aria-label="Steps of the agent">{lines}{dots}</svg></div></div>')


def steps_html(steps: dict) -> str:
    """The same steps as a list, with everything each one found."""
    rows = ""
    for i, step in steps.items():
        took = f"{step['seconds']:.1f} s" if step["seconds"] >= 0.05 else ""
        detail = " · ".join(x for x in (step["model"], took) if x)
        rows += (f'<div class="step {step["status"]}"><i>{MARKS.get(step["status"], "")}</i><div>'
                 f'<b>{escape(FULL_NAMES.get(i) or NODES[i][0])}</b><small>{escape(detail)}</small>'
                 + "".join(f"<p>{escape(note)}</p>" for note in step["notes"]) + "</div></div>")
    return f'<div class="steps">{rows}</div>'
