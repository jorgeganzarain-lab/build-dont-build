#!/usr/bin/env python3
"""Find candidate open problems and shared lessons in a clone of the transcripts.

    python3 tools/candidates.py --clone <path to growth-podcast-transcripts> [--out work/]

The code only finds candidates with broad patterns; it decides nothing. Each
candidate carries its turn plus the turn before and the three after (where a
guest usually says whether they're working on it). The output goes to work/,
which is git-ignored: it contains transcript text and is never published.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

TURN = re.compile(r"\n(?=\*\*[^*]+\*\* \(\d\d:\d\d:\d\d\))")
HEAD = re.compile(r"\*\*([^*]+)\*\* \((\d\d:\d\d:\d\d)\)\s*")

PROBLEM = re.compile(r"(?i)\b(" + "|".join([
    r"unsolved", r"open problem", r"no one has (solved|figured|cracked|built)", r"nobody (has|is|'s) (solved|doing|built|figured|cracked)",
    r"(haven't|have not|never) seen (anyone|anybody|a good)", r"(don't|do not) (really )?see (anybody|anyone)",
    r"i want to know", r"(someone|somebody) (should|needs to|has to) build", r"wish (someone|somebody|there was)",
    r"still (a |really |very )?hard (problem|thing)", r"hardest (problem|part|thing)", r"no good (solution|answer|tool)",
    r"(doesn't|does not) exist yet", r"(hasn't|has not) been solved", r"white ?space", r"nobody has cracked",
    r"still (broken|unsolved|missing)", r"there('s| is) no (tool|product|good way)", r"biggest (unsolved|open)",
    r"(please|someone|somebody) (please )?solve", r"missing (agent|piece|tool|product|layer)", r"(isn't|is not|not) (quite |really )?(ironed out|solved|there yet)",
    r"(haven't|have not|never) seen (any|a) (tool|product|company|startup)", r"i would love (to see|someone|somebody|a tool|to reach)",
    r"nobody('s| has) built", r"gap in the market", r"opportunity for (someone|somebody|startups|founders)",
    r"if (someone|somebody|anyone) (builds|built|is building)", r"(nobody|no one) (does|is doing) (this|that|it) well",
]) + r")\b")

# Second, wider sweep for problems. Its candidates get their own ids (q0001...) so the
# first sweep's ids, already judged, never move.
PROBLEM_WIDE = re.compile(r"(?i)\b(" + "|".join([
    r"(nobody|no one) (has )?(really )?figured (out|it)", r"(nobody|no one) knows how", r"we don't (yet )?know how",
    r"still (figuring|working) (it|this|that) out", r"(huge|big|massive|giant) opportunity", r"(someone|somebody)('s| is) going to build",
    r"billion[- ]dollar (company|opportunity|business)", r"(needs|has) to exist", r"should exist", r"i'd pay for",
    r"remains (a |the )?(challenge|problem|hard)", r"(hasn't|has not) been cracked", r"the (big|real|hard|unsolved) problem (is|here)",
    r"no one is (doing|building|solving)", r"(it's|it is) (still )?(an )?(unsolved|open) (question|problem)",
    r"we (still )?(haven't|have not) (solved|cracked|figured)", r"(the )?tooling (isn't|is not|doesn't|does not) (there|exist)",
]) + r")\b")

LESSON = re.compile(r"(?i)\b(" + "|".join([
    r"didn't work", r"did not work", r"(we|i) killed", r"shut (it|that|this) down", r"biggest mistake",
    r"(we|i) failed", r"it failed", r"was a (failure|flop|disaster)", r"flopped", r"mistake (we|i) made",
    r"in hindsight", r"if i could do it (again|over)", r"(we|i) got it wrong", r"never took off",
    r"sunset(ted)? (it|the)", r"all new fails", r"we learned the hard way", r"didn't pan out",
]) + r")\b")

LESSON_WIDE = re.compile(r"(?i)\b(" + "|".join([
    r"lesson (i|we) learned", r"(we|i) were wrong", r"i was wrong", r"we pivoted", r"pivot(ed)? away",
    r"(didn't|did not) (sell|land|stick|scale|convert|resonate|catch on)", r"(no one|nobody) (used|wanted|cared|bought)",
    r"we (spent|wasted) (months|a year|years|two years)", r"(biggest|my) regret", r"learned (that )?the hard way",
    r"turned out (nobody|no one|people didn't)", r"we (had to )?(rolled|roll) (it )?back", r"(we|i) underestimated",
]) + r")\b")


def episodes(clone: Path):
    for f in sorted((clone / "episodes").glob("*.md")):
        text = f.read_text(encoding="utf-8")
        meta = dict(re.findall(r'^(\w+): "?(.*?)"?$', text.split("\n---", 1)[0], re.M))
        turns = []
        for t in TURN.split(text):
            m = HEAD.match(t)
            if m:
                turns.append({"speaker": m.group(1), "at": m.group(2), "text": t[m.end():].strip()})
        yield f.name, meta, turns


def main(argv: list[str]) -> int:
    if "--clone" not in argv:
        print(__doc__)
        return 2
    clone = Path(argv[argv.index("--clone") + 1]).expanduser()
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else Path(__file__).resolve().parent.parent / "work"
    out.mkdir(exist_ok=True)
    counts = {}
    sweeps = [("problems", PROBLEM, "p", None), ("lessons", LESSON, "l", None)]
    if "--wide" in argv:
        # Only turns the first problem sweep didn't already catch.
        sweeps = [("problems-wide", PROBLEM_WIDE, "q", PROBLEM), ("lessons-wide", LESSON_WIDE, "m", LESSON)]
    for kind, pat, prefix, skip in sweeps:
        n = 0
        with open(out / f"candidates-{kind}.jsonl", "w", encoding="utf-8") as fh:
            for name, meta, turns in episodes(clone):
                for i, t in enumerate(turns):
                    m = pat.search(t["text"])
                    if not m or (skip and skip.search(t["text"])):
                        continue
                    n += 1
                    fh.write(json.dumps({
                        "id": f"{prefix}{n:04d}", "episode": name, "date": meta.get("date"),
                        "guests": meta.get("guests"), "speaker_names": meta.get("speaker_names"),
                        "youtube_url": meta.get("youtube_url"), "header_speaker": t["speaker"], "at": t["at"],
                        "match": m.group(0), "turn": t["text"][:2500],
                        "before": [{"speaker": x["speaker"], "at": x["at"], "text": x["text"][:600]} for x in turns[max(0, i - 1):i]],
                        "after": [{"speaker": x["speaker"], "at": x["at"], "text": x["text"][:900]} for x in turns[i + 1:i + 4]],
                    }) + "\n")
        counts[kind] = n
    print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
