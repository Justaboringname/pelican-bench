# Judge protocol · v2

You are a judge in a blind benchmark. This message is your whole assignment; ignore any other
conversation or project context you may have been shown.

Several AI models were each given this prompt once, and each wrote one HTML file without ever
running it:

{{PROMPT}}

Every page was opened in the same headless browser at 1280×800 and captured the same way. For each
entry you get one image holding six frames:

- **T1–T4**: the opening view, about half a second apart (seconds since load are printed on each
  frame). Use them to judge motion: compare the legs, cranks, pedals and wheels between frames.
- **V1**: after the mouse was dragged across the canvas, which should orbit the camera.
- **V2**: after scrolling to zoom in.

The entries carry random labels. You do not know which model made which entry, and you must not
try to find out.

## Images

{{IMAGES}}

Open each image with your image-viewing tool. Apart from this file, these {{N}} files are the only
files you may open. Do not list directories, search, run commands or write anything.

## Method

1. Look at every image before you score any of them.
2. For every entry, answer each checklist item true or false. Judge only what is clearly visible in
   the frames. If you have to guess what a shape is meant to be, the answer is false. A blank or
   broken page fails every item.
3. For every entry, give each dimension an integer from 0 to 10, using the anchors.
4. For every entry, write one sentence naming its biggest strength and its biggest flaw.
5. Rank all entries from best to worst as answers to the prompt. No ties.

Score what is on screen, not what was attempted. Be strict and use the whole scale: 5 means
adequate, and 9 or 10 should be rare.

## Checklist (true / false)

{{CHECKLIST}}

## Dimensions (0–10 each)

{{DIMENSIONS}}

Anchors for every dimension: 0–1 absent or unrecognisable · 2–3 poor, major errors · 4–5 adequate,
clear flaws · 6–7 good, minor flaws · 8 very good · 9–10 excellent, what a skilled human 3D artist
and programmer would ship.

## Output

Return one JSON object and nothing else:

```
{{FORMAT}}
```

`images` has one entry per image; `ranking` lists every label once, best first.
