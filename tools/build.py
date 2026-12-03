#!/usr/bin/env python3
"""Render index.html from data/problems.json and data/lessons.json.

    python3 tools/build.py

The data is embedded in the page, so index.html works from disk and on GitHub
Pages with no server and no fetch.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
REPO = "https://github.com/jorgeganzarain-lab/build-dont-build"
TOPICS = {
    "A": "Claude Code & agents", "B": "Evals & quality", "C": "Building with AI", "D": "PM career",
    "E": "Growth & onboarding", "F": "Pricing", "G": "Strategy", "H": "Customer discovery",
    "I": "Leadership & teams", "J": "Roadmaps & launches", "K": "Design", "L": "Founders & PMF",
    "M": "Content & personal brand", "N": "AI product strategy",
}
PROBLEM_FIELDS = {"id", "problem", "speaker", "episode", "date", "at", "clip", "link", "quote", "working_on_it", "topic"}
LESSON_FIELDS = {"id", "tried", "mechanism", "speaker", "episode", "date", "at", "clip", "link", "quote", "topic"}
WORKING = {"speaker's own company or product", "another named company or product", "nobody named", "not stated"}


def load(name: str) -> list[dict]:
    return json.loads((HERE / "data" / name).read_text(encoding="utf-8"))


def validate(problems: list[dict], lessons: list[dict]) -> list[str]:
    errs = []
    ids = set()
    for kind, rows, need in (("problem", problems, PROBLEM_FIELDS), ("lesson", lessons, LESSON_FIELDS)):
        for r in rows:
            missing = need - set(r)
            if missing:
                errs.append(f"{kind} {r.get('id')}: missing {sorted(missing)}")
            if r.get("id") in ids:
                errs.append(f"duplicate id {r.get('id')}")
            ids.add(r.get("id"))
            if r.get("topic") not in TOPICS:
                errs.append(f"{kind} {r.get('id')}: unknown topic {r.get('topic')!r}")
            if len(str(r.get("quote", "")).split()) > 25:
                errs.append(f"{kind} {r.get('id')}: quote longer than 25 words")
            if kind == "problem" and r.get("working_on_it") not in WORKING:
                errs.append(f"problem {r.get('id')}: working_on_it must be one of {sorted(WORKING)}")
    lesson_ids = {l["id"] for l in lessons}
    for p in problems:
        for lid in p.get("related_lessons", []):
            if lid not in lesson_ids:
                errs.append(f"problem {p['id']}: related lesson {lid} doesn't exist")
    return errs


def main() -> int:
    problems, lessons = load("problems.json"), load("lessons.json")
    errs = validate(problems, lessons)
    if errs:
        print("\n".join(errs), file=sys.stderr)
        return 1
    # What only the checks need stays in data/*.json; the page carries what it shows.
    for r in problems + lessons:
        for k in ("attribution", "attribution_reason", "episode", "at"):
            r.pop(k, None)
    data = json.dumps({"topics": TOPICS, "problems": problems, "lessons": lessons}, ensure_ascii=False)
    data = data.replace("</", "<\\/")       # never let the data close the script tag
    page = (HERE / "tools" / "template.html").read_text(encoding="utf-8")
    page = page.replace("__DATA__", data).replace("__REPO__", REPO)
    (HERE / "index.html").write_text(page, encoding="utf-8")
    print(f"index.html: {len(problems)} problems, {len(lessons)} lessons")
    return 0


if __name__ == "__main__":
    sys.exit(main())
