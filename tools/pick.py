#!/usr/bin/env python3
"""Turn a selection of classified candidates into data/problems.json and data/lessons.json.

    python3 tools/pick.py --auto 25           # provisional pick: strongest, one card per speaker
    python3 tools/pick.py --ids picked.json   # {"problems": ["p0012", ...], "lessons": ["l0040", ...]}

Reads work/candidates-*.jsonl (the turn data) and work/classified-*.jsonl (the
judgement). Only the fields the page needs are written: no transcript text
beyond the quote.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
WORK = HERE / "work"
# Wording I changed by hand after the model pass, so a new selection keeps it.
EDITS = json.loads((HERE / "tools" / "edits.json").read_text(encoding="utf-8"))
# Second of the YouTube video where each quote starts (measured by tools/clips.py).
CLIPS = json.loads((HERE / "tools" / "clips.json").read_text(encoding="utf-8"))
CONTENT_NOTE = "speaker identified from the conversation itself"


def secs(at: str) -> int:
    h, m, s = (int(x) for x in at.split(":"))
    return h * 3600 + m * 60 + s


def hms(s: int) -> str:
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def load(kind: str) -> list[dict]:
    cand = {}
    for f in sorted(WORK.glob(f"candidates-{kind}*.jsonl")):       # first sweep + wide sweep
        for line in open(f, encoding="utf-8"):
            c = json.loads(line)
            cand[c["id"]] = c
    rows = []
    for f in sorted(WORK.glob(f"classified-{kind}-*.jsonl")):
        for line in open(f, encoding="utf-8"):
            if line.strip():
                c = json.loads(line)
                rows.append({**cand[c["id"]], **c, **EDITS.get(c["id"], {})})
    return rows


def card(kind: str, r: dict) -> dict:
    out = {
        "id": r["id"], "speaker": r["speaker"], "episode": r["episode"], "date": r["date"], "at": r["at"],
        "clip": hms(CLIPS[r["id"]]), "link": f"{r['youtube_url']}&t={CLIPS[r['id']]}s", "quote": r["quote"], "topic": r["topic"],
    }
    if kind == "problems":
        out.update(problem=r["problem"], working_on_it=r["working_on_it"],
                   working_on_it_detail=r.get("working_on_it_detail"))
    else:
        out.update(tried=r["tried"], mechanism=r["mechanism"])
    # Compared in code, instead of trusting the classifier's own header_matches.
    if r["header_speaker"] != r["speaker"].replace(" (host)", ""):
        out.update(attribution="content", attribution_reason=CONTENT_NOTE)
    return out


def auto(rows: list[dict], n: int, kind: str) -> list[dict]:
    def named(r):   # the speaker must be a guest the episode's metadata names
        g = r.get("guests") or ""
        return f'"{r["speaker"]}"' in g or f'"{r["speaker"]} (' in g
    ok = [r for r in rows if r.get("keep") and not r.get("tone_risk")
          and "(host)" not in r.get("speaker", "") and named(r)]
    ok.sort(key=lambda r: (-r.get("strength", 0), r["date"] or ""), reverse=False)
    seen, pick = set(), []
    for r in ok:
        if r["speaker"] in seen:
            continue
        seen.add(r["speaker"])
        pick.append(r)
        if len(pick) == n:
            break
    return pick


def main(argv: list[str]) -> int:
    out = {}
    for kind in ("problems", "lessons"):
        rows = load(kind)
        if "--auto" in argv:
            chosen = auto(rows, int(argv[argv.index("--auto") + 1]), kind)
        elif "--ids" in argv:
            sel = json.loads(Path(argv[argv.index("--ids") + 1]).read_text())
            if kind in sel:
                ids = sel[kind]
            else:
                # The selection sheet exports {"...": {"problems:p0012": true, ...}}: take the ticked ones.
                flat = {}
                stack = [sel]
                while stack:
                    d = stack.pop()
                    for k, v in d.items():
                        if isinstance(v, dict):
                            stack.append(v)
                        else:
                            flat[k] = v
                ids = [k.split(":", 1)[1] for k, v in flat.items() if k.startswith(kind + ":") and v is True]
            by = {r["id"]: r for r in rows}
            chosen = [by[i] for i in ids]
        else:
            print(__doc__)
            return 2
        chosen.sort(key=lambda r: r["date"] or "", reverse=True)
        out[kind] = [card(kind, r) for r in chosen]
        (HERE / "data" / f"{kind}.json").write_text(json.dumps(out[kind], indent=2, ensure_ascii=False) + "\n")
    print(f"data/: {len(out['problems'])} problems, {len(out['lessons'])} lessons")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
