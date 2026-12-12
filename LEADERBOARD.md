# Leaderboard · pelican-bicycle

Round 001 · 2026-12-12 · rubric v1 · primary judge: Claude Mythos 5.2 · 4 AI judges · playwright-webkit 26.4

![round 001](rounds/001/sheet.jpg)

| # | Model | Score | Checklist | Pelican | Bicycle | Riding | Coherence | Craft | All judges | Human | Via |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Claude Mythos 5.2 | **90.0** | 20/20 | 8 | 8 | 8 | 8 | 8 | 88.0 ± 2.3 · rank 1.00 | — | claude-code-workflow |
| 2 | Claude Opus 5.5 | **88.0** | 20/20 | 7 | 8 | 8 | 8 | 7 | 86.2 ± 2.8 · rank 2.25 | — | claude-code-workflow |
| 3 | Claude Haiku 5.5 | **77.5** | 19/20 | 6 | 6 | 6 | 6 | 6 | 70.5 ± 4.8 · rank 3.50 | — | claude-code-workflow |
| 4 | Claude Sonnet 5.5 | **69.0** | 18/20 | 5 | 5 | 5 | 4 | 5 | 72.0 ± 7.6 · rank 3.25 | — | claude-code-workflow |

Score (0–100) = 50% checklist (20 yes/no items) + 50% quality (mean of 5 dimensions, 0–10 each), from the primary judge. “All judges” is the mean ± sd of that score over every AI judge, and their mean rank. One drawing per model and one round: treat gaps of a few points as noise.

## Every judge

Score (rank given). `*` marks a judge scoring its own drawing.

| Model | Claude Mythos 5.2 | Claude Opus 5.5 | Claude Sonnet 5.5 | Claude Haiku 5.5 |
|---|---|---|---|---|
| Claude Mythos 5.2 | 90.0 (#1)* | 86.5 (#1) | 90.0 (#1) | 85.5 (#1) |
| Claude Opus 5.5 | 88.0 (#2) | 89.0 (#2)* | 85.0 (#2) | 83.0 (#3) |
| Claude Haiku 5.5 | 77.5 (#3) | 68.5 (#4) | 69.5 (#3) | 66.5 (#4)* |
| Claude Sonnet 5.5 | 69.0 (#4) | 70.5 (#3) | 65.5 (#4)* | 83.0 (#2) |

Ranking agreement between AI judges (Kendall's W, 1 = same order): 0.78

- Claude Mythos 5.2 judging itself: rank #1, 90.0 pts; the other judges gave it rank 1.00, 87.3 pts.
- Claude Opus 5.5 judging itself: rank #2, 89.0 pts; the other judges gave it rank 2.33, 85.3 pts.
- Claude Sonnet 5.5 judging itself: rank #4, 65.5 pts; the other judges gave it rank 3.00, 74.2 pts.
- Claude Haiku 5.5 judging itself: rank #4, 66.5 pts; the other judges gave it rank 3.33, 71.8 pts.

## What the primary judge saw

- **Claude Mythos 5.2**: Biggest strength is the polished, characterful illustration with a convincing pelican (crest, hooked bill, pouch, webbed feet on the pedals) in a full beach scene; biggest flaw is that the handlebar is almost entirely hidden under the wingtip, with an odd pointed white thigh shape hanging across the top tube. Passed every checklist item.
- **Claude Opus 5.5**: Biggest strength is a complete, correctly connected bicycle (saddle, dashed chain, crank, both pedals) with the bird properly seated, feet on pedals and wingtip on the grip; biggest flaw is the pelican's anatomy, with a tiny head and thin neck against an oversized bill and long stilt-like legs. Passed every checklist item.
- **Claude Haiku 5.5**: Biggest strength is the dynamic forward-leaning riding pose with a clear handlebar grip and soft, pleasant shading; biggest flaw is the weak limb anatomy (a separate tube arm besides the wing, noodle legs ending in a bare hook for a foot) and no visible saddle. Failed: A saddle is clearly drawn.
- **Claude Sonnet 5.5**: Biggest strength is a clean, readable frame with the feet placed on both pedals; biggest flaw is the grey pipe-like arm sprouting from a white knob at the neck base that overlaps the wing and overshoots the stub handlebar, alongside a missing saddle and chain. Failed: A saddle is clearly drawn; No rendering defects: no stray shapes, no key part hidden by wrong layering, no obviously broken paths.
