# CLAUDE.md — pelican-bench

_Last updated: 2026-12-12_

A benchmark: every model gets the same prompt once, draws an SVG blind, and is judged blind.
`README.md` has the architecture; this file is how to operate it without breaking comparability.

## Rules that keep results valid

- `tasks/*/TASK.md`, `tasks/*/rubric.json` and `JUDGE.md` are frozen at their version. Never edit
  them in place once a round has used them: bump the version and re-run every model.
- One attempt per model. Never regenerate a drawing because it came out badly, and never pass
  `--replace` to `bench.py add` unless the first run was invalid (wrong model ran, harness error).
  Say why in `--note`.
- Do not look at `renders/` or the unblinded sheet and then act as a judge yourself. Judges are
  fresh agents that see only their own `rounds/NNN/blind/<slot>/` folder.
- Never tell a drawing agent anything beyond the task prompt, and never tell a judge which model
  drew what.

## Drawing with Claude models

1. `python3 bench.py jobs-draw <fresh dir outside the repo> <model-id>...` writes `draw-run.js`.
2. Run it with the Workflow tool (`scriptPath`). Each agent writes one SVG to the staging dir.
3. Verify before filing, from the workflow's `agent-*.jsonl` transcripts:
   - the model that actually answered (`message.model`) is the intended one. `claude-mythos-5-2`
     has no Workflow alias: its job leaves the model unset and inherits the session's model, so it
     is only valid when this session runs on Mythos;
   - the agent made exactly one tool call, a Write to its output path.
4. `python3 bench.py add <model-id> <svg> --name "…" --harness claude-code-workflow --effort high`.

Other vendors: `python3 bench.py prompt [--out PATH]` is the prompt; run it in their own harness
and `add` the result with `--harness` set.

## Judging

1. `python3 bench.py round --primary claude-mythos-5-2 --cross <model-id>...`
2. Run `rounds/NNN/blind/judge-run.js` with the Workflow tool. Save the returned array to a file.
3. `python3 bench.py ingest <file>`, then `python3 bench.py score`.
4. The user ranks blind in `rounds/NNN/gallery.html` (open it in Safari), saves, and
   `python3 bench.py human <downloaded json>` adds their column.

When reporting results to the user before they have ranked, do not name which drawing is whose.

## Layout

- `bench.py` is the whole tool; stdlib plus Playwright (WebKit) for rendering.
- `workflows/*.js` are templates; `bench.py` writes run copies with the jobs baked in, because
  Workflow `args` arrive as a string and long prompts are easy to mangle when pasted.
- `rounds/*/blind/` and `rounds/*/gallery.html` are not committed (machine paths, large); both are
  rebuilt by `bench.py round` / `bench.py score`.
