#!/usr/bin/env python3
"""Generate the README banner (hero, dark and light).

One layout function fed a theme dict, so the two variants share geometry exactly
and differ only in colour.
Output: the parent directory of this script (assets/).
Run: python3 assets/build/gen.py
"""
import os

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Arial, sans-serif'
MONO = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'

THEMES = {
    "dark": dict(
        bg="#181818", panel="#212121", hair="#2f2f2f",
        text="#ecece8", muted="#9b9a94",
        clay="#d97757", sage="#9bb07c",
        conn="#5a5955", node="#333332",
    ),
    "light": dict(
        bg="#faf9f5", panel="#ffffff", hair="#e6e3d9",
        text="#1f1e1c", muted="#6f6d66",
        # #c96442 is 3.70:1 on #faf9f5; #b3532f keeps the hue and reaches 4.75:1.
        clay="#b3532f", sage="#5f7347",
        conn="#c4bfb2", node="#dedacf",
    ),
}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def hero(t):
    W, H = 1280, 420
    s = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        'role="img" aria-labelledby="t">',
        '<title id="t">' + esc("pelican-bench: one prompt goes to every model; the entries A to D are "
                               "built under the same rules, captured the same way, judged blind and scored on one rubric.") + "</title>",
        f"""<style>
.sans {{ font-family: {SANS}; }}
.mono {{ font-family: {MONO}; }}
.tx {{ fill: {t['text']}; }}
.mu {{ fill: {t['muted']}; }}
.clay {{ fill: {t['clay']}; }}
.sage {{ fill: {t['sage']}; }}
.eyebrow {{ font-size: 22px; letter-spacing: 4px; }}
.title {{ font-size: 72px; font-weight: 700; letter-spacing: -1.5px; }}
.tag {{ font-size: 28px; }}
.node {{ font-size: 24px; font-weight: 600; }}
.sub {{ font-size: 22px; }}
.cap {{ font-size: 22px; }}
</style>""",
        # 1px hairline border drawn on the half-pixel so it stays crisp.
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="20" fill="{t["bg"]}" '
        f'stroke="{t["hair"]}" stroke-width="1"/>',
    ]

    # Left: wordmark
    s.append('<text class="mono eyebrow mu" x="72" y="104">MODEL BENCHMARK</text>')
    s.append('<text class="sans title tx" x="68" y="188">pelican-bench</text>')
    for i, line in enumerate([
        "The same prompt for every model.",
        "One attempt, the same rules.",
        "Judged blind, on one leaderboard.",
    ]):
        s.append(f'<text class="sans tag mu" x="72" y="{250 + 40 * i}">{line}</text>')

    # Right: one prompt fans out to four anonymous entries
    cy = 210
    main_x, main_w, main_h = 640, 212, 100
    main_r = main_x + main_w
    ent_x, ent_w, ent_h = 936, 84, 48
    ent_ys = [cy - 117, cy - 39, cy + 39, cy + 117]
    caps = ["same rules", "same capture", "blind judges", "one rubric"]
    stem_end = main_r + 22
    ctrl = (stem_end + ent_x) / 2

    s.append(f'<g fill="none" stroke="{t["conn"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">')
    for yc in ent_ys:
        s.append(f'<path d="M{main_r} {cy} H{stem_end} C{ctrl} {cy} {ctrl} {yc} {ent_x} {yc}"/>')
    s.append("</g>")

    s.append(f'<rect x="{main_x}" y="{cy - main_h / 2}" width="{main_w}" height="{main_h}" rx="14" '
             f'fill="{t["panel"]}" stroke="{t["node"]}" stroke-width="1.5"/>')
    s.append(f'<circle cx="{main_x + 22}" cy="{cy - 18}" r="5" fill="{t["clay"]}"/>')
    s.append(f'<text class="sans node tx" x="{main_x + 36}" y="{cy - 10}">One prompt</text>')
    s.append(f'<text class="sans sub mu" x="{main_x + 36}" y="{cy + 22}">3D pelican page</text>')
    s.append(f'<text class="mono cap clay" x="{main_x + 2}" y="{cy + main_h / 2 + 38}">one attempt</text>')

    for yc, name, cap in zip(ent_ys, "ABCD", caps):
        s.append(f'<rect x="{ent_x}" y="{yc - ent_h / 2}" width="{ent_w}" height="{ent_h}" rx="12" '
                 f'fill="{t["panel"]}" stroke="{t["node"]}" stroke-width="1.5"/>')
        s.append(f'<circle cx="{ent_x + 22}" cy="{yc}" r="5" fill="{t["sage"]}"/>')
        s.append(f'<text class="sans node tx" x="{ent_x + 38}" y="{yc + 8}">{name}</text>')
        s.append(f'<text class="mono cap sage" x="{ent_x + ent_w + 22}" y="{yc + 7}">{cap}</text>')

    s.append("</svg>")
    return "\n".join(s) + "\n"


def main():
    for name, t in THEMES.items():
        path = os.path.join(OUT, f"hero-{name}.svg")
        with open(path, "w", encoding="utf-8") as f:
            f.write(hero(t))
        print("wrote", os.path.relpath(path))


if __name__ == "__main__":
    main()
