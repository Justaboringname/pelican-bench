# CLAUDE.md — pelican-bench

_Last updated: 2026-12-12_

A benchmark: every model gets the same Three.js prompt once, writes one HTML file without running
it, and is judged blind from captured frames. `README.md` has the architecture; this file is how
to operate it without breaking comparability.

## Rules that keep results valid

- `tasks/*/PROMPT.txt`, `tasks/*/rubric.json` and `JUDGE.md` are frozen at their version. Never
  edit them in place once a round has used them: bump the version and re-run every model.
- The prompt is the community one (niaonao/pelecanus), verbatim. Do not reword it.
- One attempt per model. Never regenerate an entry because it came out badly, and never pass
  `--replace` to `bench.py add` unless the first run was invalid (wrong model ran, harness error).
  Say why in `--note`.
- Do not look at `captures/` or the unblinded sheet and then act as a judge yourself. Judges are
  fresh agents that see only their own `rounds/NNN/blind/<slot>/` folder.
- Never tell a drawing agent anything beyond what `bench.py prompt --out` prints, and never tell
  a judge which model made what.

## Drawing with Claude models

1. `python3 bench.py jobs-draw <fresh dir outside the repo> <model-id>...` writes `draw-run.js`.
2. Run it with the Workflow tool (`scriptPath`). Each agent writes one HTML file to the staging dir.
3. Verify before filing, from the workflow's `agent-*.jsonl` transcripts:
   - the model that actually answered (`message.model`) is the intended one. `claude-mythos-5-2`
     has no Workflow alias: its job leaves the model unset and inherits the session's model, so it
     is only valid when this session runs on Mythos;
   - the agent made exactly one tool call before handing back, a Write to its output path.
4. `python3 bench.py add <model-id> <html> --name "…" --harness claude-code-workflow --effort high`.

Other vendors: `python3 bench.py prompt` is the prompt (`--out PATH` wraps it for an agent CLI);
run it in their own harness and `add` the result with `--harness` set.

## Judging

1. `python3 bench.py round --primary claude-mythos-5-2 --cross <model-id>...` (captures first).
2. Run `rounds/NNN/blind/judge-run.js` with the Workflow tool.
3. `python3 bench.py ingest <the workflow's output file>`, then `python3 bench.py score`.
4. The user ranks blind in `rounds/NNN/gallery.html` (open it in Safari), saves, and
   `python3 bench.py human <downloaded json>` adds their column.

When reporting results to the user before they have ranked, do not name which entry is whose.

## Layout

- `bench.py` is the whole tool; stdlib plus Playwright (WebKit) and Pillow for capture.
- `workflows/*.js` are templates; `bench.py` writes run copies with the jobs baked in, because
  Workflow `args` arrive as a string and long prompts are easy to mangle when pasted.
- Not committed: `rounds/*/blind/` and `rounds/*/gallery.html` (machine paths, large) and the raw
  frame PNGs under `captures/`. All are rebuilt by `bench.py capture` / `round` / `score`.
- README: `README.md` and `README.zh.md` say the same thing; change both. The banner is generated
  by `assets/build/gen.py`; edit that and re-run it, never the SVGs.
