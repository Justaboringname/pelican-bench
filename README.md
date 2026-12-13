<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <img src="assets/hero-light.svg" width="100%" alt="pelican-bench. The same prompt for every model. One attempt, the same rules. Judged blind, on one leaderboard.">
</picture>

<br>

[![License: MIT](https://img.shields.io/badge/license-MIT-788c5d?style=flat-square)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-788c5d?style=flat-square)
![Three.js pelican test](https://img.shields.io/badge/benchmark-Three.js%20pelican-d97757?style=flat-square)

**English** · [简体中文](README.zh.md)

</div>

## What this is

Every time a model ships, someone on X hands it one sentence, "make a 3D page of a pelican riding
a bicycle and use everything you've got", lets it work, and posts what comes back: sometimes a
bird on a bike, sometimes a whole game with weather, cameras and achievements. This repo pins
that down: the same sentence, one attempt per model under the same rules, the same headless
capture, blind scoring, one leaderboard.

Results: [LEADERBOARD.md](LEADERBOARD.md)

![latest round](rounds/001/sheet.jpg)

## The prompt

One sentence, in Chinese, exactly as it circulates
([post](https://x.com/interjc/status/2102669018897522755),
[repo](https://github.com/yhyu13/opus55-3d-games)), minus the request to upload the result:

```text
生成一个鹈鹕骑自行车的 3D 页面，尽可能把你所有的能力全部都用上.
```

"Make a 3D page of a pelican riding a bicycle; use every ability you have, as fully as you can."
The exact text is [tasks/pelican-allout/PROMPT.txt](tasks/pelican-allout/PROMPT.txt).

What the model is allowed to do is the same for everyone and is printed by
`python3 bench.py prompt --out PATH`: deliver one HTML file; libraries may come from a public CDN
and everything else must be generated in code; run, preview and fix as often as it likes with the
[preview tool](preview.py) it is handed (headless screenshots plus script errors); no web search,
no package installs, nothing outside its own folder.

## How it works

```
tasks/pelican-allout/PROMPT.txt     the prompt, identical for every model
        │  one attempt; the model may run and fix its own page
        ▼
submissions/<model>/pelican-allout.html  (+ meta.json: harness, effort, date)
        │  bench.py capture        headless WebKit, 1280×800, the same inputs for every page
        ▼
captures/pelican-allout/<model>/    six frames + frame rate, script errors, on-screen text
        │  bench.py round          each judge gets its own shuffle: A, B, C, …
        ▼
rounds/NNN/blind/<judge>/           the judge sees frames and the rubric, never names
        │  judges: one primary model, optional cross-judges, you
        ▼
rounds/NNN/judgments/<judge>.json
        │  bench.py score
        ▼
LEADERBOARD.md · results.json · sheet.jpg · gallery.html
```

Every entry gets the same six frames: the page as it loads (T1); two frames half a second apart
after a click and Enter (T2, T3, to see whether legs, cranks and wheels move together); one after
W and ↑ are held and D and → tapped (K1); one after a mouse drag (V1); one after zooming in (V2).

## Scoring

Each judge fills in, per entry ([rubric](tasks/pelican-allout/rubric.json), [protocol](JUDGE.md)):

- a **checklist** of 23 yes/no items. Three are measured by the capture script (no script error,
  not a blank canvas, animates on its own). Twenty are answered from the frames: the bicycle, the
  pelican, the riding, the world, the interaction, and whether anything is broken.
- six **quality** scores from 0 to 10: pelican, bicycle, riding, world, ambition, polish.
- a full **ranking** of the round, best to worst.

Score (0–100) = 50% checklist + 50% quality, taken from the primary judge. The leaderboard also
shows what every other judge gave, how much the judges agree (Kendall's W), what each model did
with its own entry, and your ranking next to theirs.

## Add a model

An agent asked to enter or judge a model on its own (Codex, say) should follow
[AGENTS.md](AGENTS.md): it runs the contestant and the judge as fresh processes that never see
the repo, the rubric or the other entries.

```bash
# an agent CLI: stage a folder (prompt + rules + preview tool) and hand it over
codex exec -m MODEL "$(python3 bench.py prompt --out /tmp/pb/MODEL/pelican-allout.html)"
python3 bench.py add MODEL /tmp/pb/MODEL/pelican-allout.html --name "…" --harness codex-cli --effort xhigh

# chat or API, single reply: paste the bare prompt, save the reply
python3 bench.py prompt | pbcopy
python3 bench.py add MODEL reply.txt --name "…" --harness chat
```

Claude models run through Claude Code's Workflow tool: `python3 bench.py jobs-draw OUT_DIR
claude-opus-5-5 … --effort xhigh` writes a ready-to-run script, one agent per model.

`add` refuses to overwrite: the first attempt is the one that counts. The harness and effort are
recorded next to every result, because a single reply and an agent that can test its page are
not the same contest.

## Judge a round

```bash
python3 bench.py round --primary claude-mythos-5-2 --cross claude-opus-5-5 claude-sonnet-5-5
# run rounds/NNN/blind/judge-run.js with the Workflow tool, then:
python3 bench.py ingest <the workflow's output file>
python3 bench.py score
open -a Safari rounds/NNN/gallery.html      # rank them blind: frames, "Play live", then reveal
python3 bench.py human ~/Downloads/pelican-bench-NNN-human.json
```

Every round re-judges all entries with fresh shuffles, so a new model is always scored in the
same sitting as the old ones.

## What keeps it comparable

- The prompt and the rubric are versioned files; a change means a new version and a full re-run,
  not an edit.
- One attempt under one set of rules, with the same preview tool for everyone.
- One browser, the same moments and the same inputs for every entry.
- Judges get shuffled labels, a different shuffle each, and are told to score only what is on screen.

## What it does not tell you

One entry per model is one sample: gaps of a few points are noise. Scores depend on the judge
model, so compare rows within a round. Six still frames say little about how a game plays, which
is why you get the live pages. Each harness adds its own system prompt; that is recorded, not
controlled, and Claude Code's Workflow tool also shows every agent the user message that started
the run.

## Requirements

Python 3.9+, `pip install playwright pillow && playwright install webkit`. Many entries load
Three.js from a CDN, so capturing needs a network connection.

## Credits

The pelican on a bicycle began as Simon Willison's SVG test. The one-sentence 3D prompt is the
one shared by [@interjc](https://x.com/interjc/status/2102669018897522755) and used in
[yhyu13/opus55-3d-games](https://github.com/yhyu13/opus55-3d-games).
