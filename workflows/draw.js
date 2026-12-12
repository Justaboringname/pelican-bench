export const meta = {
  name: 'pelican-bench-draw',
  description: 'Each listed model answers the task once, from the identical prompt, and saves one SVG',
  phases: [{ title: 'Draw', detail: 'one agent per model, single pass, no tools but one file write' }],
}

// `python3 bench.py jobs-draw OUT_DIR MODEL_ID...` writes a copy of this script with the jobs baked in
// (OUT_DIR/draw-run.js). Run that copy; `args` is only the fallback.
let A = args
if (typeof A === 'string') { try { A = JSON.parse(A) } catch (e) { A = {} } }
if (!A || !A.task_prompt || !Array.isArray(A.jobs) || !A.jobs.length) throw new Error('draw: run the copy written by `bench.py jobs-draw`')

const replies = await parallel(A.jobs.map(j => () => {
  const opts = { label: `draw:${j.id}`, phase: 'Draw' }
  if (j.agent_model) opts.model = j.agent_model // unset = inherit the session's model
  if (A.effort) opts.effort = A.effort
  // same text for every model; only the output path differs (see task_prompt() in bench.py)
  return agent(`${A.task_prompt}\n\nOutput path: ${j.out}\n`, opts)
}))

return A.jobs.map((j, i) => ({ id: j.id, out: j.out, reply: replies[i] == null ? null : String(replies[i]).slice(0, 200) }))
