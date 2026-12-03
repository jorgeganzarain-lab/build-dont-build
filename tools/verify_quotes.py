#!/usr/bin/env python3
"""Check every quote on the page against your own clone of the transcripts.

    python3 tools/verify_quotes.py --clone <path to growth-podcast-transcripts>

For each card: the episode exists, a turn starts at the card's
`at`, the quote is in that turn word for word (only whitespace, curly quotes and
case are normalised), and the link points at the card's `clip` in that episode's
video (tools/clips.py checks that the quote is heard there). The speaker must be
one the episode lists; when I identified the speaker from the conversation itself,
the card says so with "attribution": "content", and verify lists it.

It also runs decoys that must fail: a quote with one word changed, a quote moved
to the next turn, a link off by a minute, and a name the episode doesn't list. If any decoy
passes, verify fails.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
TURN = re.compile(r"\n(?=\*\*[^*]+\*\* \(\d\d:\d\d:\d\d\))")
HEAD = re.compile(r"\*\*([^*]+)\*\* \((\d\d:\d\d:\d\d)\)")


def norm(s: str) -> str:
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", s).strip().lower()


def secs(at: str) -> int:
    h, m, s = (int(x) for x in at.split(":"))
    return h * 3600 + m * 60 + s


_cache: dict[str, tuple[dict, list]] = {}


def episode(clone: Path, name: str):
    if name not in _cache:
        text = (clone / "episodes" / name).read_text(encoding="utf-8")
        meta = dict(re.findall(r'^(\w+): "?(.*?)"?$', text.split("\n---", 1)[0], re.M))
        turns = [(m.group(1), m.group(2), t) for t in TURN.split(text) if (m := HEAD.match(t))]
        _cache[name] = (meta, turns)
    return _cache[name]


def check(clone: Path, c: dict) -> tuple[str | None, str | None]:
    """(error, attribution note). error None = the card holds."""
    if not (clone / "episodes" / c["episode"]).is_file():
        return "episode file not found", None
    meta, turns = episode(clone, c["episode"])
    at = [t for t in turns if t[1] == c["at"]]
    if not at:
        return f"no turn starts at {c['at']}", None
    label, _, body = at[0]
    if norm(c["quote"]) not in norm(body):
        return "quote not in that turn word for word", None
    want = f"{meta.get('youtube_url')}&t={secs(c['clip'])}s"
    if c["link"] != want:
        return f"link should be {want}", None
    note = None
    speaker = c["speaker"].replace(" (host)", "")
    # The name must be spelled as the episode's own metadata spells it.
    guests = re.findall(r'"([^"]+)"', meta.get("guests", ""))
    # (Some entries carry an archive remark: "Henry Schuck (speakers not separated)".)
    if not any(g == speaker or g.startswith(speaker + " (") for g in guests) and speaker != meta.get("host"):
        return f"{speaker!r} is not in this episode's guests {guests}", None
    if label != speaker:
        if c.get("attribution") != "content" or not c.get("attribution_reason"):
            return "speaker and turn don't match; add attribution: content and a reason", None
        note = f"{speaker}: {c['attribution_reason']}"
    return None, note


def main(argv: list[str]) -> int:
    if "--clone" not in argv:
        print(__doc__)
        return 2
    clone = Path(argv[argv.index("--clone") + 1]).expanduser()
    cards = json.loads((HERE / "data" / "problems.json").read_text()) + \
        json.loads((HERE / "data" / "lessons.json").read_text())
    bad, notes = 0, []
    for c in cards:
        err, note = check(clone, c)
        bad += err is not None
        if note:
            notes.append(f"{c['id']}: {note}")
        print(f"{'ok   ' if err is None else 'FAIL '} {c['id']:<6} {c['speaker']:<26} {c['at']}  {err or ''}")

    first = cards[0]
    _, turns = episode(clone, first["episode"])
    idx = [t[1] for t in turns].index(first["at"])
    d1 = copy.deepcopy(first); w = d1["quote"].split(); w[-1] = "zebra"; d1["quote"] = " ".join(w)
    d2 = copy.deepcopy(first); d2["at"] = turns[idx + 1][1] if idx + 1 < len(turns) else "99:99:99"
    d3 = copy.deepcopy(first); d3["link"] = d3["link"].replace(f"t={secs(first['clip'])}s", f"t={secs(first['clip']) + 60}s")
    d4 = copy.deepcopy(first); d4["speaker"] = "Someone Else"; d4["attribution"] = "content"; d4["attribution_reason"] = "decoy"
    decoys = {"one word changed": d1, "moved to the next turn": d2, "link off by a minute": d3,
              "a name not in the episode": d4}
    caught = 0
    for name, d in decoys.items():
        red = check(clone, d)[0] is not None
        caught += red
        print(f"{'red  ' if red else 'WRONG'} decoy: {name}")
    if notes:
        print("\nSpeaker identified from the conversation:")
        for n in notes:
            print(f"  {n}")
    print(f"\n{len(cards) - bad} of {len(cards)} quotes hold; {caught} of {len(decoys)} decoys caught.")
    return 0 if bad == 0 and caught == len(decoys) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
