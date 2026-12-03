#!/usr/bin/env python3
"""Find the second of the YouTube video where each quote starts, using YouTube's own captions.

The archive's timestamps mark where a turn starts in the audio transcript, and its AGENTS.md
says they can be offset from the video. So the play button uses a second measured here: the
quote is located in the word-by-word captions of the video and the link starts two seconds
earlier.

Get the captions of the videos you need first (one file per video, named <video id>.en*.json3):

    yt-dlp --skip-download --write-auto-subs --sub-langs en-orig --sub-format json3 \\
           -o '%(id)s.%(ext)s' <video url>

    python3 tools/clips.py check --captions <folder>     # the cards on the page
    python3 tools/clips.py measure --captions <folder>   # every candidate in work/ -> tools/clips.json

check fails if a quote isn't heard within 8 seconds of its link, or if its words don't match the
captions. Captions are machine-made too, so a card passes with at least 80% of its words. It also
runs a decoy (every link moved by a minute) that must fail for every card.
"""
from __future__ import annotations

import collections
import difflib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
LEAD = 2            # seconds of run-up before the quote
MAX_WAIT = 8        # the quote must start at most this long after the link
MIN_MATCH = 0.8     # share of the quote's words found in the captions


def words(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", s.lower().replace("’", "").replace("'", ""))


def captions(folder: Path, video: str) -> list[tuple[str, float]] | None:
    """[(word, second)] for a video, or None if its captions aren't there."""
    files = sorted(folder.glob(f"{video}.en*.json3"), key=lambda f: "orig" not in f.name)
    if not files:
        return None
    out = []
    for e in json.loads(files[0].read_text(encoding="utf-8")).get("events", []):
        if e.get("aAppend"):
            continue
        for s in e.get("segs", []):
            t = (e.get("tStartMs", 0) + s.get("tOffsetMs", 0)) / 1000
            out += [(w, t) for w in words(s.get("utf8", ""))]
    return out


def locate(quote: str, caps: list[tuple[str, float]], near: float | None = None) -> tuple[float, float]:
    """(share of the quote's words found, second where it starts), best place in the whole video.
    `near` breaks ties when the same words are said twice (a clip in the intro, for instance)."""
    q, heard = words(quote), [w for w, _ in caps]
    where = collections.defaultdict(list)
    for i, w in enumerate(heard):
        where[w].append(i)
    votes: collections.Counter = collections.Counter()
    for j, w in enumerate(q):
        for i in where[w]:
            votes[i - j] += 1 / (1 + len(where[w]) ** 0.5)
    score = {d: sum(votes.get(d + k, 0) for k in range(-4, 5)) for d in votes}
    best = (0.0, float("inf"), 0.0)
    for d in sorted(score, key=lambda d: -score[d])[:40]:
        lo = max(0, d - 6)
        blocks = [b for b in difflib.SequenceMatcher(None, q, heard[lo:lo + len(q) + 14], autojunk=False)
                  .get_matching_blocks() if b.size]
        if not blocks:
            continue
        hit = round(sum(b.size for b in blocks) / len(q), 2)
        start = caps[max(0, lo + blocks[0].b - blocks[0].a)][1]
        dist = abs(start - near) if near is not None else 0.0
        if (hit, -dist) > (best[0], -best[1]):
            best = (hit, dist, start)
    return best[0], best[2]


def video_id(url: str) -> str:
    return re.search(r"v=([\w-]+)", url).group(1)


def secs(at: str) -> int:
    h, m, s = (int(x) for x in at.split(":"))
    return h * 3600 + m * 60 + s


def cmd_measure(folder: Path) -> int:
    sys.path.insert(0, str(HERE / "tools"))
    from pick import load
    target, missing = HERE / "tools" / "clips.json", []
    clips = json.loads(target.read_text()) if target.is_file() else {}
    for kind in ("problems", "lessons"):
        for r in load(kind):
            if not r.get("keep"):
                continue
            caps = captions(folder, video_id(r["youtube_url"]))
            if not caps:
                missing.append(r["id"])
                continue
            hit, start = locate(r["quote"], caps, secs(r["at"]))
            clips[r["id"]] = max(0, int(start) - LEAD)
            print(f"{r['id']:<6} {r['speaker']:<24} turn {secs(r['at']):>5}  quote {start:8.1f}  "
                  f"offset {start - secs(r['at']):+8.1f}  words {hit:.0%}")
    target.write_text(json.dumps(clips, indent=1, sort_keys=True) + "\n")
    print(f"\n{len(clips)} clips in tools/clips.json; no captions for: {', '.join(missing) or 'none'}")
    return 1 if missing else 0


def holds(card: dict, caps: list[tuple[str, float]]) -> str | None:
    """None if the quote is heard right after the link, else what's wrong."""
    link = int(re.search(r"&t=(\d+)s$", card["link"]).group(1))
    near = [(w, t) for w, t in caps if link - 1 <= t <= link + MAX_WAIT + 45]
    if not near:
        return "the link is past the end of the captions"
    hit, start = locate(card["quote"], near, link)
    if hit < MIN_MATCH:
        return f"only {hit:.0%} of its words are heard after the link"
    if start - link > MAX_WAIT:
        return f"starts {start - link:.0f}s after the link"
    return None


def cmd_check(folder: Path) -> int:
    cards = [c for k in ("problems", "lessons") for c in json.loads((HERE / "data" / f"{k}.json").read_text())]
    good = caught = 0
    for c in cards:
        caps = captions(folder, video_id(c["link"]))
        err = "no captions file for this video" if not caps else holds(c, caps)
        good += err is None
        if caps:
            moved = dict(c, link=re.sub(r"&t=(\d+)s$", lambda m: f"&t={int(m.group(1)) + 60}s", c["link"]))
            caught += holds(moved, caps) is not None
        print(f"{'ok   ' if err is None else 'FAIL '} {c['id']:<6} {c['speaker']:<24} {c['clip']}  {err or ''}")
    print(f"\n{good} of {len(cards)} quotes are heard right after their link; "
          f"{caught} of {len(cards)} decoys caught (link moved by a minute).")
    return 0 if good == caught == len(cards) else 1


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[0] not in {"measure", "check"} or argv[1] != "--captions":
        print(__doc__)
        return 2
    folder = Path(argv[2]).expanduser()
    return cmd_measure(folder) if argv[0] == "measure" else cmd_check(folder)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
