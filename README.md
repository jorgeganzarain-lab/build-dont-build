# Build / Don't Build

Before you build something, two questions are worth a few minutes: has someone with experience
already named this problem, and what did people learn when they tried something close to it?

This is a page with two columns, made from the transcripts of
[The Growth Podcast with Aakash Gupta](https://www.news.aakashg.com):

- **Build**: problems guests said were still open when they said it. Each card says who said it,
  when, the words they used, and who, if anyone, they said is working on it.
- **Don't build (yet)**: lessons guests shared from bets of their own that didn't work out, with
  what got in the way, in my words, and their line in theirs.

Every quote is word for word, and the play button starts the YouTube video two seconds before it.

![Build / Don't Build](screenshot.png)

Page: https://jorgeganzarain-lab.github.io/build-dont-build/ (or open `index.html` from disk, no server needed).

## Why a curated list

I started by counting. The word "unsolved" appears 5 times in the whole archive, in 4 episodes,
so ranking problems by how many guests mention them would give almost every problem a count of 1.
A count looks rigorous and tells you nothing here, so I went for a short list that someone has
read.

The other thing I found is that an open problem and a pitch often come in the same breath: a guest
says something is the biggest unsolved problem and, a few sentences later, that their platform has
built a framework for it. That's useful to know before you start, so every problem card has a
"Who says they're working on it" field. It only reports what the guest said in the same
conversation: their own company, another company they named, nobody, or nothing said.

## How it was made

The code finds, a model judges, and I decide.

1. `tools/candidates.py` sweeps every turn of the 166 episodes with broad patterns ("unsolved",
   "I haven't seen anyone", "somebody please solve", "didn't work", "biggest mistake"...). It keeps
   each candidate with the turn before and the three after, where the speaker usually says whether
   they're building it. It found 179 candidate problems and 142 candidate lessons.
2. A model answers closed questions about each candidate: is it a specific open problem (or a bet
   of the speaker's own that didn't work), who is actually speaking judged by content, the exact
   words, and who's working on it. That left 29 problems and 33 lessons.
3. I picked the cards on the page from those, 11 problems and 9 lessons, and listened to each one
   on YouTube.
4. `tools/verify_quotes.py` checks every card against a clone of the transcript archive (see below).

## Every quote is checkable

```bash
git clone https://github.com/aakashg/growth-podcast-transcripts
python3 tools/verify_quotes.py --clone growth-podcast-transcripts
```

For each card it checks that the quote is in the turn it names, word for word, that the YouTube
link points at the card's clip, and that the speaker is a guest the episode's own metadata lists. It also runs four decoys that must fail (one word changed, the quote moved to the next turn,
the link off by a minute, a name the episode doesn't list). If a decoy passes, the check fails.

The archive says it up front: transcripts are machine-made, so a quote gets checked before it's
published. In a few cards I identified the speaker from the conversation itself. Their data says
`"attribution": "content"`, and `verify_quotes.py` lists them.

The play buttons have their own check. The archive's timestamps follow the audio transcript and can
be offset from the video (its AGENTS.md explains it), so `tools/clips.py` finds each quote in
YouTube's own captions and the link starts two seconds before it. If you download the captions, you
can run it too:

```bash
python3 tools/clips.py check --captions <folder with the .json3 files>
```

## Use it with idea-validator

Aakash's [idea-validator skill](https://github.com/aakashg/pm-claude-skills/blob/main/skills/idea-validator/SKILL.md)
has a Graveyard step: has this been tried and failed, and what's different now? I think of this
page as data for that step. The lessons are in `data/lessons.json` with what was tried, what got in
the way and the link, so you can paste the relevant ones into the conversation when you run it.

## What it doesn't do

- "Said open on" is the date of the episode. Some of these problems may be solved by now, and some
  guests may have changed their minds.
- It's a curated list from one podcast. A problem missing here hasn't been shown to be solved.
- "Who says they're working on it" only covers what was said in that conversation. "Not stated"
  only means the guest didn't say, there.
- The lessons are the guests' own accounts of their own bets. I summarised the mechanism in my
  words; the quote is theirs.

## Files

- `data/problems.json`, `data/lessons.json`: the cards (metadata, short quotes and links only).
- `tools/build.py`: renders `index.html` from the data.
- `tools/candidates.py`, `tools/pick.py`: the candidate sweep and the selection. Their working files
  contain transcript text and stay out of the repo.
- `tools/edits.json`: the wording I changed by hand after the model pass.
- `tools/clips.json`, `tools/clips.py`: the second each quote starts in the video, and how it's measured.
- `tools/verify_quotes.py`: the check above.

## Credits

Quotes from [The Growth Podcast with Aakash Gupta](https://www.news.aakashg.com), from its public
transcript archive at https://github.com/aakashg/growth-podcast-transcripts. No guest reviewed or
endorses this page. The summaries are mine; the words in quotation marks are the guests'.

Code under the MIT license. Built by Jorge Ganzarain ([teklabia.com](https://teklabia.com)).
