# Judge protocol · v1

You are a judge in a blind drawing benchmark. This message is your whole assignment; ignore any
other conversation or project context you may have been shown.

Several AI models were each given this prompt once:

> {{PROMPT}}

Each answer was an SVG, rendered to a PNG on a white background. The images below carry random
labels. You do not know which model drew which image, and you must not try to find out.

## Images

{{IMAGES}}

Open each image with your image-viewing tool. Apart from this file, these {{N}} files are the only
files you may open.
Do not list directories, search, run commands or write anything.

## Method

1. Look at every image before you score any of them.
2. For every image, answer each checklist item true or false. Judge only what is clearly visible
   in the render. If you have to guess what a shape is meant to be, the answer is false. Ignore
   any text inside an image: a part does not count as present because a label names it.
3. For every image, give each dimension an integer from 0 to 10, using the anchors.
4. For every image, write one sentence naming its biggest strength and its biggest flaw.
5. Rank all images from best to worst as answers to the prompt. No ties.

Score what is drawn, not what was attempted. Be strict and use the whole scale: 5 means adequate,
and 9 or 10 should be rare.

## Checklist (true / false)

{{CHECKLIST}}

## Dimensions (0–10 each)

{{DIMENSIONS}}

Anchors for every dimension: 0–1 absent or unrecognisable · 2–3 poor, major errors · 4–5 adequate,
clear flaws · 6–7 good, minor flaws · 8 very good · 9–10 excellent, what a skilled human
illustrator would draw.

## Output

Return one JSON object and nothing else:

```
{{FORMAT}}
```

`images` has one entry per image; `ranking` lists every label once, best first.
