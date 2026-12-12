# pelican-bench

One fixed prompt, one attempt per model, blind judging, one leaderboard.

The first task is the classic: **draw a pelican riding a bicycle, as SVG** (after Simon Willison's
test). A model gets the prompt once and writes the SVG without ever seeing it rendered. The picture
is then rendered, stripped of its name, and scored by a judge model against a fixed rubric, and by
you.

Results: [LEADERBOARD.md](LEADERBOARD.md)

## How it works

```
tasks/pelican-bicycle/TASK.md      the prompt, identical for every model
        │  one attempt, one pass, no preview
        ▼
submissions/<model-id>/pelican-bicycle.svg  (+ meta.json: harness, effort, date, rule check)
        │  bench.py render        Playwright WebKit, 1200×900, white background
        ▼
renders/pelican-bicycle/<model-id>.png
        │  bench.py round         each judge gets its own shuffle: A.png, B.png, …
        ▼
rounds/NNN/blind/<judge>/          the judge sees images and the rubric, never names
        │  judges: one primary model, optional cross-judges, you
        ▼
rounds/NNN/judgments/<judge>.json
        │  bench.py score
        ▼
LEADERBOARD.md · rounds/NNN/results.json · sheet.jpg · gallery.html
```

## Scoring

Each judge fills in, per image ([rubric](tasks/pelican-bicycle/rubric.json), [protocol](JUDGE.md)):

- a **checklist** of 20 yes/no facts (do the wheels have spokes, is there a throat pouch, is a foot
  on a pedal, …), which is the part that does not depend on taste;
- five **quality** scores from 0 to 10: pelican, bicycle, riding, coherence, craft;
- a full **ranking** of the round, best to worst.

Score (0–100) = 50% checklist + 50% quality, taken from the primary judge. The leaderboard also
shows what every other judge gave, how much the judges agree (Kendall's W), what each judge did
with its own drawing, and your ranking next to theirs.

## Add a model

Any way of getting the prompt in and one SVG out counts. The prompt is always the output of
`python3 bench.py prompt`; the harness used is recorded next to the result.

```bash
# chat or API: paste the prompt, save the reply to a file
python3 bench.py prompt | pbcopy
python3 bench.py add gpt-6.3 reply.txt --name "GPT-6.3" --harness chatgpt

# an agent CLI: give it the prompt with an output path
codex exec -m MODEL "$(python3 bench.py prompt --out /tmp/pb/answer.svg)"
python3 bench.py add MODEL /tmp/pb/answer.svg --name "…" --harness codex-cli
```

Claude models run through Claude Code's Workflow tool: `python3 bench.py jobs-draw OUT_DIR
claude-opus-5-5 …` writes a ready-to-run script, one agent per model.

`add` refuses to overwrite: the first attempt is the one that counts.

## Judge a round

```bash
python3 bench.py round --primary claude-mythos-5-2 --cross claude-opus-5-5 claude-sonnet-5-5
# run rounds/NNN/blind/judge-run.js with the Workflow tool, save what it returns, then:
python3 bench.py ingest judgments.json
python3 bench.py score
open -a Safari rounds/NNN/gallery.html      # rank them yourself, blind, then reveal
python3 bench.py human ~/Downloads/pelican-bench-NNN-human.json
```

Every round re-judges all submissions with fresh shuffles, so a new model is always scored in the
same sitting as the old ones.

## What keeps it comparable

- The prompt and the rubric are versioned files; a change means a new version, not an edit.
- One attempt, written blind. The model never sees its render and cannot iterate.
- The same renderer for everyone. SVGs are loaded as images, so scripts and external files cannot run.
- Judges get shuffled labels, a different shuffle each, and the instruction to score only what is visible.
- `bench.py check` flags rule violations (`<text>`, embedded images, wrong canvas, over 60 kB).

## What it does not tell you

One drawing per model is one sample: gaps of a few points are noise. Scores depend on the judge
model, so compare rows within a round, not across rounds with different judges. The harness
(chat, API, agent CLI) adds its own system prompt; it is recorded, not controlled. Claude Code's
Workflow tool, for one, also shows every agent the user message that started the run. The task
text itself is checked to arrive word for word.

## Requirements

Python 3.9+, `pip install playwright && playwright install webkit`.
