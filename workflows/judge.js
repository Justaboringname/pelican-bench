export const meta = {
  name: 'pelican-bench-judge',
  description: 'Blind judging: each judge model scores the shuffled, unlabelled renders against the rubric',
  phases: [{ title: 'Judge', detail: 'one agent per judge, each with its own label shuffle' }],
}

// `python3 bench.py round ...` writes a copy of this script with the jobs baked in
// (rounds/NNN/blind/judge-run.js). Run that copy; `args` is only the fallback.
let A = args
if (typeof A === 'string') { try { A = JSON.parse(A) } catch (e) { A = {} } }
if (!A || !A.schema || !Array.isArray(A.jobs)) throw new Error('judge: run the copy written by `bench.py round`')

const jobs = A.jobs.filter(j => j.claude_code)
const skipped = A.jobs.filter(j => !j.claude_code).map(j => j.slot)
if (skipped.length) log(`not Claude Code models, run them elsewhere with their PROMPT.md: ${skipped.join(', ')}`)

const judgments = await parallel(jobs.map(j => () => {
  const opts = { label: `judge:${j.slot}`, phase: 'Judge', schema: A.schema }
  if (j.agent_model) opts.model = j.agent_model // unset = inherit the session's model
  return agent(`You are a judge in a blind drawing benchmark. Your whole assignment is in this file: ${j.prompt_file}\nRead it and follow it exactly. Ignore any other conversation or project context you may have been shown.`, opts)
}))

// Save this array to a file and run `python3 bench.py ingest FILE`.
return jobs.map((j, i) => ({ slot: j.slot, judgment: judgments[i] }))
