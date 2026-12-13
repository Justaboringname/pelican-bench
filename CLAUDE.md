# CLAUDE.md — pelican-bench

_Last updated: 2026-12-12_

A benchmark: every model gets the same one-sentence prompt ("a 3D page of a pelican riding a
bicycle, use everything you've got"), builds one HTML file under the same rules, and is judged
blind from captured frames. `README.md` has the architecture; this file is how to operate it
without breaking comparability.

## Rules that keep results valid

- `tasks/*/PROMPT.txt`, `tasks/*/rubric.json`, `JUDGE.md`, `preview.py` and the `WRAP` text in
  `bench.py` are frozen at their version. Never edit them in place once a round has used them:
  bump the version and re-run every model.
- The prompt is the one that circulates on X, verbatim. Do not reword it.
- One attempt per model. Never regenerate an entry because it came out badly, and never pass
  `--replace` to `bench.py add` unless the first run was invalid (wrong model ran, harness error).
  Say why in `--note`.
- Do not look at `captures/` or the unblinded sheet and then act as a judge yourself. Judges are
  fresh agents that see only their own `rounds/NNN/blind/<slot>/` folder.
- Never tell a drawing agent anything beyond what `bench.py prompt --out` prints, never give it
  the path of this repo (it holds the rubric), and never tell a judge which model made what.

## Drawing with Claude models

1. `python3 bench.py jobs-draw <fresh dir outside the repo> <model-id>... --effort xhigh` stages
   one folder per model (with its copy of `preview.py`) and writes `draw-run.js`.
2. Run it with the Workflow tool (`scriptPath`). Agents may run and fix their page, so a run can
   take an hour and a few million tokens per model: check the usage bars first and say so.
3. Verify before filing, from the workflow's `agent-*.jsonl` transcripts:
   - the model that actually answered (`message.model`) is the intended one. `claude-mythos-5-2`
     has no Workflow alias: its job leaves the model unset and inherits the session's model, so it
     is only valid when this session runs on Mythos (the same goes for a Mythos judge);
   - every file the agent wrote or command it ran stayed inside its own folder, and it did not
     search the web or install anything.
4. `python3 bench.py add <model-id> <html> --name "…" --harness claude-code-workflow --effort xhigh`.

Other vendors: follow `AGENTS.md` (written for Codex). In short, `python3 bench.py prompt --out PATH` stages a folder and prints the wrapped prompt
for an agent CLI; `python3 bench.py prompt` is the bare sentence for a single chat or API reply.
`add` the result with `--harness` and `--effort` set.

## Judging

1. `python3 bench.py round --primary claude-mythos-5-2 --cross <model-id>...` (captures first).
2. Run `rounds/NNN/blind/judge-run.js` with the Workflow tool.
3. `python3 bench.py ingest <the workflow's output file>`, then `python3 bench.py score`.
4. The user ranks blind in `rounds/NNN/gallery.html` (open it in Safari), saves, and
   `python3 bench.py human <downloaded json>` adds their column.

When reporting results to the user before they have ranked, do not name which entry is whose.

## Layout

- `bench.py` is the whole tool; stdlib plus Playwright (WebKit) and Pillow for capture.
  `preview.py` is the stand-alone screenshot tool every contestant gets a copy of.
- `workflows/*.js` are templates; `bench.py` writes run copies with the jobs baked in, because
  Workflow `args` arrive as a string and long prompts are easy to mangle when pasted.
- Not committed: `rounds/*/blind/` and `rounds/*/gallery.html` (machine paths, large) and the raw
  frame PNGs under `captures/`. All are rebuilt by `bench.py capture` / `round` / `score`.
- README: `README.md` and `README.zh.md` say the same thing; change both. The banner is generated
  by `assets/build/gen.py`; edit that and re-run it, never the SVGs.
