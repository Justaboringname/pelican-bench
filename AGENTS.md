# AGENTS.md — running pelican-bench

_Last updated: 2026-12-12_

You have probably been asked to enter yourself in this benchmark and to judge a round. This file
is the whole procedure. Read `README.md` for what the benchmark is; read this before you run
anything.

**Yes, your model is the contestant and the judge.** But you, in this session, have already seen
the rubric, the other entries and the answer key in this repo, and the Claude entries were made
without any of that. So you enter and judge by starting a fresh copy of your own model with
`codex exec`, in a folder outside this repo, that is given only what is listed below. Your entry is
whatever that fresh copy builds; your judgment is whatever that fresh copy scores. In this session
you only set things up, check, file and report.

## Rules

- Never edit `tasks/*/PROMPT.txt`, `tasks/*/rubric.json`, `JUDGE.md`, `preview.py`, or the `WRAP`
  text and capture code in `bench.py`. Every entry so far was made and judged under them.
- One attempt per model. Do not rerun the contestant because you dislike the result, and never
  pass `--replace` to `bench.py add` unless the run itself failed (crash, wrong model, usage limit);
  say why in `--note`.
- Give the contestant nothing but the text `bench.py prompt --out` prints. Give a judge nothing but
  its `PROMPT.md` and its images. No hints, no examples, no other entries, no names.
- The contestant and judge processes must start outside this repo (`-C` below). Codex loads every
  `AGENTS.md` between the working folder and the git root, so starting inside the repo would hand
  them this file.
- Work from the repo root. Python 3.9+, Playwright with WebKit, and Pillow must be installed
  (`pip install playwright pillow && playwright install webkit`).

## 1. Enter a model

Pick an id (lowercase, e.g. `gpt-6.3-astra`) and a display name (e.g. `GPT-6.3 Astra`).

```bash
ID=gpt-6.3-astra
mkdir -p /tmp/pb
python3 bench.py prompt --out /tmp/pb/$ID/pelican-allout.html > /tmp/pb/$ID-prompt.txt
```

That stages `/tmp/pb/$ID/` with its own copy of `preview.py` and writes the contestant's prompt:
the one-sentence task plus the rules every contestant got (one HTML file; libraries from a public
CDN only; may run, preview and fix as often as it likes; no web search, no installs, nothing outside
its folder; no sound before a click).

Run the contestant in a fresh process, at the same effort the Claude entries had (xhigh):

```bash
codex exec -m $ID -c model_reasoning_effort="xhigh" -s danger-full-access \
  --skip-git-repo-check -C /tmp/pb/$ID -o /tmp/pb/$ID-reply.txt "$(cat /tmp/pb/$ID-prompt.txt)"
```

Run it exactly like this, with `danger-full-access` (no sandbox). The owner of this repo has
approved it, and it is required: the preview tool has to start a browser and load Three.js from a
CDN, which the default sandbox blocks, and the Claude entries ran with the same access. If the
contestant cannot start a browser or reach the CDN anyway, do not work around it; say so in
`--note` and in your report.

Check the result before filing it:

- `/tmp/pb/$ID/pelican-allout.html` exists and is a complete HTML document;
- the run stayed in `/tmp/pb/$ID/` and did not search the web or install anything (read the
  session log Codex printed).

File it:

```bash
python3 bench.py add $ID /tmp/pb/$ID/pelican-allout.html --name "GPT-6.3 Astra" \
  --harness codex-cli --effort xhigh --note "codex exec, danger-full-access, allowed to run and fix its page with preview.py"
```

`add` refuses to overwrite an existing entry. `python3 bench.py check` lists static warnings, such as
a page that names a model on screen (which breaks the blind).

## 2. Judge a round

Start a new round. It captures any new entry (six frames in headless WebKit), shuffles all entries
for each judge, and writes one blind folder per judge:

```bash
python3 bench.py round --primary $ID
```

Add `--cross <id> ...` for more judges. Claude ids (`claude-opus-5-5`, `claude-sonnet-5-5`,
`claude-haiku-5-5`) are run from Claude Code with the `judge-run.js` it prints; any other id is
run as below. The round number is printed (`round 002: ...`).

For each non-Claude judge, run a fresh read-only process that sees only its folder's prompt and
images:

```bash
R=rounds/002            # the round just created
J=$ID                   # the judge's id
D=$PWD/$R/blind/$J
codex exec -m $J -c model_reasoning_effort="xhigh" -s read-only --skip-git-repo-check -C /tmp/pb \
  $(for f in $D/*.jpg; do printf -- '-i %s ' "$f"; done) \
  -o /tmp/pb/judge-$J.txt "$(cat $D/PROMPT.md)"
python3 bench.py ingest /tmp/pb/judge-$J.txt --slot $J --round 002
```

`ingest` accepts the judge's last message as is, prose or code fence around the JSON included, and
rejects it if a label, checklist item or score is missing. If it is rejected, run that judge again
from scratch; do not fix its JSON by hand.

Then build the leaderboard:

```bash
python3 bench.py score
```

## 3. Hand back

- Commit everything except what `.gitignore` excludes (`rounds/*/blind/`, `rounds/*/gallery.html`,
  raw frame PNGs). Push only if the person asked you to.
- Tell the person the round is ready and that `rounds/NNN/gallery.html` (open it in Safari) lets
  them rank the entries blind, play each page live, and then reveal. Do not tell them which entry
  is whose, or paste the leaderboard, until they say they have ranked.
- Mention anything that went wrong: a run cut off, a sandbox that blocked the preview, a judge that
  had to be rerun, a page that names its model on screen.
