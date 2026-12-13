# Judge protocol · v3

You are a judge in a blind benchmark. This message is your whole assignment; ignore any other
conversation or project context you may have been shown.

Several AI models were each given this one-sentence prompt, in Chinese ("Make a 3D page of a
pelican riding a bicycle; use every ability you have, as fully as you can."):

{{PROMPT}}

Each model delivered one HTML file. Every page was opened in the same headless browser at 1280×800
and put through the same inputs. For each entry you get one image holding six frames:

- **T1**: the page as it loads.
- **T2, T3**: after one click on the centre of the page and the Enter key (to get past any start
  screen), half a second apart. Use them to judge motion: compare legs, cranks, pedals and wheels.
- **K1**: after W and the up arrow were held for about a second and D and the right arrow were
  tapped.
- **V1**: after the mouse was dragged across the page, which usually orbits the camera.
- **V2**: after scrolling to zoom in.

Each entry also comes with the text that was on screen at the end. Treat it as a list of what the
page claims to do, not as proof: score what the frames show.

The entries carry random labels. You do not know which model made which entry, and you must not
try to find out.

## Entries

{{IMAGES}}

Open each image with your image-viewing tool. Apart from this file, these {{N}} images are the
only files you may open. Do not list directories, search, run commands or write anything.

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
