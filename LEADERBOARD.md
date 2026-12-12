# Leaderboard · pelican-3d

Round 001 · 2026-12-12 · rubric v1 · primary judge: Claude Mythos 5.2 · 4 AI judges · playwright-webkit 26.4

![round 001](rounds/001/sheet.jpg)

| # | Model | Score | Checklist | Pelican | Bicycle | Riding | Scene | Polish | All judges | Human | Size | Via |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | [Claude Opus 5.5](submissions/claude-opus-5-5/pelican-3d.html) | **89.0** | 23/23 | 7 | 8 | 8 | 8 | 8 | 85.3 ± 7.2 · rank 1.00 | — | 77 kB | claude-code-workflow |
| 2 | [Claude Mythos 5.2](submissions/claude-mythos-5-2/pelican-3d.html) | **82.8** | 22/23 | 7 | 7 | 7 | 7 | 7 | 75.7 ± 10.7 · rank 2.00 | — | 38 kB | claude-code-workflow |
| 3 | [Claude Sonnet 5.5](submissions/claude-sonnet-5-5/pelican-3d.html) | **80.8** | 22/23 | 6 | 6 | 7 | 7 | 7 | 71.2 ± 11.8 · rank 3.00 | — | 43 kB | claude-code-workflow |
| 4 | [Claude Haiku 5.5](submissions/claude-haiku-5-5/pelican-3d.html) | **54.0** | 17/23 | 2 | 5 | 3 | 4 | 3 | 46.3 ± 6.3 · rank 4.00 | — | 24 kB | claude-code-workflow |

Score (0–100) = 50% checklist (23 yes/no items: 3 measured by the capture script, 20 answered by the judge) + 50% quality (mean of 5 dimensions, 0–10 each), from the primary judge. “All judges” is the mean ± sd of that score over every AI judge, and their mean rank. One attempt per model and one round: treat gaps of a few points as noise.

## Every judge

Score (rank given). `*` marks a judge scoring its own entry.

| Model | Claude Mythos 5.2 | Claude Opus 5.5 | Claude Sonnet 5.5 | Claude Haiku 5.5 |
|---|---|---|---|---|
| Claude Opus 5.5 | 89.0 (#1) | 84.8 (#1)* | 92.0 (#1) | 75.5 (#1) |
| Claude Mythos 5.2 | 82.8 (#2)* | 75.5 (#2) | 83.8 (#2) | 60.6 (#2) |
| Claude Sonnet 5.5 | 80.8 (#3) | 67.1 (#3) | 80.7 (#3)* | 56.3 (#3) |
| Claude Haiku 5.5 | 54.0 (#4) | 45.1 (#4) | 47.3 (#4) | 38.7 (#4)* |

Ranking agreement between AI judges (Kendall's W, 1 = same order): 1.00

- Claude Mythos 5.2 judging itself: rank #2, 82.8 pts; the other judges gave it rank 2.00, 73.3 pts.
- Claude Opus 5.5 judging itself: rank #1, 84.8 pts; the other judges gave it rank 1.00, 85.5 pts.
- Claude Sonnet 5.5 judging itself: rank #3, 80.7 pts; the other judges gave it rank 3.00, 68.1 pts.
- Claude Haiku 5.5 judging itself: rank #4, 38.7 pts; the other judges gave it rank 4.00, 48.8 pts.

## What the primary judge saw

- **Claude Opus 5.5** (61 fps): Biggest strength is the complete, cleanly modelled bicycle (chainring, fenders, basket, saddle) with a well-seated pelican gripping the bars in a bright, well-framed park scene; biggest flaw is the very long, straight, thin neck that makes the bird read partly as a swan or egret. Passed every checklist item.
- **Claude Mythos 5.2** (61 fps): Biggest strength is the unmistakable pelican bill with a large orange pouch set in an atmospheric golden-hour beach scene with a detail-rich bike; biggest flaw is the odd ribbed neck and disc-like wing patches seen from behind, plus a very dark road that leaves the drivetrain hard to read. Failed: A chain or chainring is modelled.
- **Claude Sonnet 5.5** (61 fps): Biggest strength is a rich, crisply lit countryside with a helmeted pelican properly seated, pedalling and gripping the bars; biggest flaw is that the bird is small in the opening framing, with a shallow pouch and crude black blobs on the wings when seen up close. Failed: A chain or chainring is modelled.
- **Claude Haiku 5.5** (61 fps): Biggest strength is the decent spoked wheels and frame with legs that do cycle; biggest flaw is that the bird is a neckless blob lying flat along the bike with a giant bill resting through the front wheel, hiding any saddle or handlebars, and dragging barely changes the view. Failed: Handlebars are clearly modelled; A saddle is clearly modelled; A throat pouch hangs under the bill; Wings or feet hold the handlebars; V1 shows a clearly different camera angle from T4: dragging orbits the view; No obvious defects: no parts passing through each other, floating loose, or missing chunks of geometry.
