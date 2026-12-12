<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <img src="assets/hero-light.svg" width="100%" alt="pelican-bench. The same prompt for every model. One attempt, written blind. Judged blind, on one leaderboard.">
</picture>

<br>

[![License: MIT](https://img.shields.io/badge/license-MIT-788c5d?style=flat-square)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-788c5d?style=flat-square)
![Three.js pelican test](https://img.shields.io/badge/benchmark-Three.js%20pelican-d97757?style=flat-square)

**English** · [简体中文](README.zh.md)

</div>

## What this is

Every time a model ships, someone on X runs "a pelican riding a bicycle": ask for an interactive
3D scene in Three.js, get back one HTML file, and post a screen recording of whether the feet
really stay on the pedals. This repo pins that down: the same prompt, one attempt per model, the
same headless capture, blind scoring, one leaderboard.

Results: [LEADERBOARD.md](LEADERBOARD.md)

![latest round](rounds/001/sheet.jpg)

## The prompt

Taken verbatim from [niaonao/pelecanus](https://github.com/niaonao/pelecanus), the gallery of 30+
models that many of those posts use. It is in Chinese; in English it reads:

```text
Create a sophisticated, interactive 3D web scene using Three.js: a pelican riding a bicycle.

The pelican, bicycle, environment, animation, lighting, camera, and interactions are all
implemented procedurally. The pelican needs to realistically ride a bicycle with coordinated leg,
pedal, wheel, and body movements.

Do not use SVG, 2D Canvas, external 3D models, or pre-rendered animations.

The final output is a complete HTML file that can run directly in modern browsers.
```

The exact text every model gets is [tasks/pelican-3d/PROMPT.txt](tasks/pelican-3d/PROMPT.txt).
The model writes the file in one pass and may not run or preview it before handing it in.

## How it works

```
tasks/pelican-3d/PROMPT.txt        the prompt, identical for every model
        │  one attempt, never run
        ▼
submissions/<model>/pelican-3d.html  (+ meta.json: harness, effort, date)
        │  bench.py capture        headless WebKit, 1280×800, the same inputs for every page
        ▼
captures/pelican-3d/<model>/       six frames + frame rate, script errors, does it move
        │  bench.py round          each judge gets its own shuffle: A, B, C, …
        ▼
rounds/NNN/blind/<judge>/          the judge sees frames and the rubric, never names
        │  judges: one primary model, optional cross-judges, you
        ▼
rounds/NNN/judgments/<judge>.json
        │  bench.py score
        ▼
LEADERBOARD.md · results.json · sheet.jpg · gallery.html
```

Every entry gets the same six frames: four of the opening view half a second apart (T1–T4, to see
whether legs, cranks, pedals and wheels move together), one after a mouse drag (V1, does the
camera orbit) and one after scrolling to zoom in (V2).

## Scoring

Each judge fills in, per entry ([rubric](tasks/pelican-3d/rubric.json), [protocol](JUDGE.md)):

- a **checklist** of 23 yes/no items. Three are measured by the capture script (no script error,
  not a blank canvas, animates on its own). Twenty are answered from the frames (spokes, a throat
  pouch, both feet on their pedals in every one of T1–T4, …).
- five **quality** scores from 0 to 10: pelican, bicycle, riding, scene, polish.
- a full **ranking** of the round, best to worst.

Score (0–100) = 50% checklist + 50% quality, taken from the primary judge. The leaderboard also
shows what every other judge gave, how much the judges agree (Kendall's W), what each model did
with its own entry, and your ranking next to theirs.

## Add a model

Any way of getting the prompt in and one HTML file out counts; the harness used is recorded next
to the result.

```bash
# chat or API: paste the prompt, save the reply to a file
python3 bench.py prompt | pbcopy
python3 bench.py add gpt-6.3-astra reply.txt --name "GPT-6.3 Astra" --harness chatgpt

# an agent CLI: give it the prompt with an output path
codex exec -m MODEL "$(python3 bench.py prompt --out /tmp/pb/answer.html)"
python3 bench.py add MODEL /tmp/pb/answer.html --name "…" --harness codex-cli
```

Claude models run through Claude Code's Workflow tool: `python3 bench.py jobs-draw OUT_DIR
claude-opus-5-5 …` writes a ready-to-run script, one agent per model.

`add` refuses to overwrite: the first attempt is the one that counts.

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
- One attempt, never run before delivery. The model does not see what it wrote in motion.
- One browser, the same moments and the same mouse input for every entry.
- Judges get shuffled labels, a different shuffle each, and are told to score only what is on screen.

## What it does not tell you

One entry per model is one sample: gaps of a few points are noise. Scores depend on the judge
model, so compare rows within a round. Still frames say little about smoothness, which is why you
get the live pages. Each harness (chat, API, agent CLI) adds its own system prompt; that is
recorded, not controlled, and Claude Code's Workflow tool also shows every agent the user message
that started the run.

## Requirements

Python 3.9+, `pip install playwright pillow && playwright install webkit`. Many entries load
Three.js from a CDN, so capturing needs a network connection.

## Credits

The pelican on a bicycle began as Simon Willison's SVG test. The Three.js prompt is from
[niaonao/pelecanus](https://github.com/niaonao/pelecanus).
