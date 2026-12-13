#!/usr/bin/env python3
"""Open a page in headless WebKit and save screenshots, so a model can look at its own work.

  preview.py PAGE.html [--at 2,5] [--click] [--keys KeyW,ArrowUp] [--drag] [--zoom]

Screenshots go to a `preview/` folder next to the page; script errors are printed.
A copy of this file is handed to every contestant, so it must stand alone.
"""
import argparse
import sys
from pathlib import Path


# Pages may synthesise sound; nothing a headless run does should reach the speakers.
MUTE_JS = """(() => {
  const connect = AudioNode.prototype.connect, sinks = new WeakMap();
  AudioNode.prototype.connect = function (target, ...rest) {
    if (target instanceof AudioDestinationNode) {
      let g = sinks.get(target.context);
      if (!g) { g = target.context.createGain(); g.gain.value = 0; connect.call(g, target); sinks.set(target.context, g); }
      return connect.call(this, g, ...rest);
    }
    return connect.call(this, target, ...rest);
  };
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () { this.muted = true; return play.call(this); };
  if (window.speechSynthesis) window.speechSynthesis.speak = () => {};
})();"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page")
    ap.add_argument("--at", default="2,5", help="seconds after load to take a screenshot, comma separated")
    ap.add_argument("--click", action="store_true", help="click the centre of the page and press Enter first")
    ap.add_argument("--keys", default="", help="keys to hold together for a second, e.g. KeyW,ArrowUp,Space")
    ap.add_argument("--drag", action="store_true", help="drag the mouse across the page")
    ap.add_argument("--zoom", action="store_true", help="scroll to zoom in")
    a = ap.parse_args()
    page_path = Path(a.page).resolve()
    if not page_path.exists():
        sys.exit(f"preview: {page_path} does not exist")
    out = page_path.parent / "preview"
    out.mkdir(exist_ok=True)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("preview: needs Playwright (pip install playwright && playwright install webkit)")

    w, h = 1280, 800
    errors, shots = [], []
    with sync_playwright() as p:
        b = p.webkit.launch()
        page = b.new_page(viewport={"width": w, "height": h})
        page.add_init_script(MUTE_JS)
        page.on("pageerror", lambda e: errors.append("uncaught: " + str(e)[:400]))
        page.on("console", lambda m: errors.append("console: " + m.text[:400]) if m.type == "error" else None)

        def snap(name):
            path = out / f"{len(shots) + 1:02d}-{name}.png"
            page.screenshot(path=str(path))
            shots.append(path)

        page.goto(page_path.as_uri(), wait_until="load", timeout=30000)
        if a.click:
            page.wait_for_timeout(1000)
            page.mouse.click(w // 2, h // 2)
            page.keyboard.press("Enter")
        t = 0.0
        for s in sorted(float(x) for x in a.at.split(",") if x.strip()):
            page.wait_for_timeout(max(0, int((s - t) * 1000)))
            t = s
            snap(f"t{s:g}s")
        keys = [k.strip() for k in a.keys.split(",") if k.strip()]
        if keys:
            for k in keys:
                page.keyboard.down(k)
            page.wait_for_timeout(1000)
            snap("keys-held")
            for k in keys:
                page.keyboard.up(k)
        if a.drag:
            page.mouse.move(w // 2, h // 2)
            page.mouse.down()
            page.mouse.move(w // 2 + 320, h // 2 - 60, steps=24)
            page.mouse.up()
            page.wait_for_timeout(500)
            snap("after-drag")
        if a.zoom:
            page.mouse.move(w // 2, h // 2)
            for _ in range(2):
                page.mouse.wheel(0, -480)
                page.wait_for_timeout(150)
            page.wait_for_timeout(500)
            snap("after-zoom")
        fps = page.evaluate("new Promise(r => { let n = 0; const t0 = performance.now(); const f = () => { n++; "
                            "performance.now() - t0 < 1000 ? requestAnimationFrame(f) : r(n) }; requestAnimationFrame(f) })")
        b.close()

    for s in shots:
        print("saved:", s)
    print("frames per second:", fps)
    print("script errors:", "none" if not errors else "")
    for e in dict.fromkeys(errors):
        print("  " + e)


if __name__ == "__main__":
    main()
