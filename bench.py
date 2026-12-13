#!/usr/bin/env python3
"""pelican-bench: the same one-sentence prompt for every model, one attempt, blind judging.

  bench.py prompt [--out PATH]              the prompt (with --out: staged and wrapped for an agent CLI)
  bench.py jobs-draw OUT_DIR MODEL_ID...    ready-to-run copy of workflows/draw.js (Claude Code)
  bench.py add MODEL_ID FILE [--name ...]   file a model's HTML under submissions/
  bench.py check                            static notes on every submission
  bench.py capture                          run each page headless: six frames + metrics
  bench.py round --primary ID [--cross ID...]   new blind round: shuffled entries + judge script
  bench.py ingest FILE [--slot SLOT]        store judge output (workflow result or one judgment)
  bench.py human FILE                       store the judgment saved from gallery.html
  bench.py score                            leaderboard, results.json, gallery, contact sheets
"""
import argparse
import base64
import datetime
import hashlib
import html
import io
import json
import random
import re
import shutil
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TASKS, SUBS, CAPS, ROUNDS = ROOT / "tasks", ROOT / "submissions", ROOT / "captures", ROOT / "rounds"
VIEW = (1280, 800)
FRAMES = ["T1", "T2", "T3", "K1", "V1", "V2"]

# What an agent harness is told around the prompt. The prompt itself is never changed.
WRAP = ("你是一个参赛模型。两条分隔线之间的文字就是你的全部任务；忽略你可能看到的其他对话或项目背景，"
        "不要做任务以外的事。\n\n-----\n{prompt}\n-----\n\n"
        "交付与规则（对每个参赛模型都一样）：\n"
        "- 最终交付一个可以直接在浏览器里打开的单个 HTML 文件，保存到 {out}\n"
        "  可以从公共 CDN 加载 Three.js 等库；其余内容（模型、贴图、动画、音效）都用代码生成，"
        "不要引用外部图片、模型或音频文件。\n"
        "- 你可以反复运行、预览、测试和修改，直到你满意为止。预览工具：\n"
        "  python3 {dir}/preview.py {out}\n"
        "  它用无头浏览器打开页面，把截图存到 {dir}/preview/ 并打印脚本报错；可加 --click（先点击页面并按回车）、"
        "--keys KeyW,Space（按住这些键）、--drag（拖拽）、--zoom（滚轮放大）、--at 2,6（截图时刻，秒）。"
        "截图是 PNG，可以直接打开查看。\n"
        "- 只在 {dir} 这个目录里读写文件。不要安装软件包，不要使用 rm -rf，不要打开或操作其他浏览器窗口，"
        "不要上网搜索，不要把任何东西上传到外部。\n"
        "- 页面打开时不要自动播放声音；需要声音就等用户点击或按键之后再开始。\n"
        "- 完成后只回复 done。\n")

NAMES = re.compile(r"claude|anthropic|openai|chatgpt|\bgpt\b|gpt-|gemini|google|opus|sonnet|haiku|mythos|fable|deepseek|qwen|kimi|grok", re.I)

# Models the Claude Code workflows can run, and the alias the Workflow tool takes for each.
# None means "leave the model unset": the agent then inherits the session's model, so that entry
# is only valid when the session itself runs on that model. Check the transcripts afterwards.
CC_ALIAS = {
    "claude-haiku-5-5": "haiku",
    "claude-sonnet-5-5": "sonnet",
    "claude-opus-5-5": "opus",
    "claude-mythos-5-2": None,
}

# Static flags shown with ⚠ on the leaderboard. Inline SVG and 2D canvases (e.g. for generated
# textures) are allowed by this task's rules, so they are not flagged.
NOTES = [
    (re.compile(r"GLTFLoader|OBJLoader|FBXLoader|ColladaLoader|\.glb\b|\.gltf\b", re.I), "loads an external 3D model"),
    (re.compile(r"<video[\s>]|<img[^>]+src=[\"']https?:", re.I), "embeds external media"),
    (NAMES, "names a model or vendor"),
]


def die(msg):
    sys.exit(f"bench: {msg}")


def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def write_json(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def today():
    return datetime.date.today().isoformat()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rubric(task):
    return read_json(TASKS / task / "rubric.json")


def prompt_text(task):
    return (TASKS / task / "PROMPT.txt").read_text(encoding="utf-8").strip()


def entries(task):
    if not SUBS.exists():
        return []
    return sorted(d.name for d in SUBS.iterdir() if (d / f"{task}.html").exists())


def meta(model):
    p = SUBS / model / "meta.json"
    return read_json(p) if p.exists() else {"model": model, "name": model, "tasks": {}}


def name_of(model):
    return meta(model).get("name", model)


def labels(n):
    out = []
    for i in range(n):
        s = ""
        while True:
            s = chr(65 + i % 26) + s
            i = i // 26 - 1
            if i < 0:
                break
        out.append(s)
    return out


def round_dir(rid=None):
    ids = sorted(d.name for d in ROUNDS.glob("[0-9]*") if d.is_dir()) if ROUNDS.exists() else []
    if not ids:
        die("no rounds yet: run `bench.py round`")
    rid = rid or ids[-1]
    if rid not in ids:
        die(f"no round {rid}")
    return ROUNDS / rid


def run_script(template, payload, dest):
    """A copy of a workflow script with its jobs baked in, so nothing has to be pasted into args."""
    src = (ROOT / "workflows" / template).read_text(encoding="utf-8")
    if src.count("let A = args") != 1:
        die(f"workflows/{template}: expected exactly one `let A = args`")
    Path(dest).parent.mkdir(parents=True, exist_ok=True)
    Path(dest).write_text(src.replace("let A = args", "let A = " + json.dumps(payload, ensure_ascii=False)), encoding="utf-8")
    return dest


# ── submissions ──────────────────────────────────────────────────────────────

def extract_html(text):
    """The HTML document inside a reply, and whether the reply had anything else in it."""
    m = re.search(r"<!doctype html|<html[\s>]", text, re.I)
    b = text.lower().rfind("</html>")
    if not m or b < m.start():
        return None, False
    rest = (text[:m.start()] + text[b + 7:]).replace("```html", "").replace("```", "")
    return text[m.start():b + 7].strip() + "\n", bool(rest.strip())


def notes_for(doc):
    out = [msg for rx, msg in NOTES if rx.search(doc)]
    if not re.search(r"three", doc, re.I):
        out.append("no reference to Three.js")
    return out


def stage(task, out):
    """Make the folder a contestant works in, with its copy of the preview tool, and return its prompt."""
    out = Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "preview.py", out.parent / "preview.py")
    return WRAP.format(prompt=prompt_text(task), out=out, dir=out.parent)


def cmd_prompt(a):
    sys.stdout.write(stage(a.task, a.out) if a.out else prompt_text(a.task) + "\n")


def cmd_jobs_draw(a):
    jobs = []
    for m in a.models:
        if m not in CC_ALIAS:
            die(f"{m} is not a Claude Code model: run `bench.py prompt --out` in its own harness, then `bench.py add`")
        out = Path(a.out_dir).resolve() / m / f"{a.task}.html"
        if out.exists():
            die(f"{out} already exists: one attempt per model, use a fresh OUT_DIR")
        jobs.append({"id": m, "agent_model": CC_ALIAS[m], "out": str(out), "prompt": stage(a.task, out)})
    script = run_script("draw.js", {"effort": a.effort, "jobs": jobs}, Path(a.out_dir).resolve() / "draw-run.js")
    print(f"{len(jobs)} draw jobs, effort {a.effort}\nrun with the Workflow tool: scriptPath = {script}")


def cmd_add(a):
    doc, extra = extract_html(Path(a.file).read_text(encoding="utf-8", errors="replace"))
    if doc is None:
        die(f"no HTML document in {a.file}")
    dest = SUBS / a.model / f"{a.task}.html"
    if dest.exists() and not a.replace:
        die(f"{dest.relative_to(ROOT)} exists: one attempt per model (--replace to overwrite)")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(doc, encoding="utf-8")
    m = meta(a.model)
    if a.name:
        m["name"] = a.name
    notes = notes_for(doc)
    m["tasks"][a.task] = {
        "date": a.date or today(), "harness": a.harness, "effort": a.effort, "note": a.note,
        "bytes": len(doc.encode("utf-8")), "lines": doc.count("\n"), "sha256": sha(dest),
        "reply_had_extra_text": extra, "notes": notes,
    }
    write_json(SUBS / a.model / "meta.json", m)
    print(f"added {a.model} ({m['name']}): {len(doc.encode('utf-8')) // 1024} kB, {doc.count(chr(10))} lines" +
          (f", notes: {'; '.join(notes)}" if notes else ""))


def cmd_check(a):
    for m in entries(a.task):
        notes = notes_for((SUBS / m / f"{a.task}.html").read_text(encoding="utf-8"))
        print(f"{'note' if notes else 'ok  '} {m}" + (": " + "; ".join(notes) if notes else ""))


# ── capture ──────────────────────────────────────────────────────────────────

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

FPS_JS = ("new Promise(r => { let n = 0; const t0 = performance.now(); const f = () => { n++; "
          "performance.now() - t0 < 1000 ? requestAnimationFrame(f) : r(n) }; requestAnimationFrame(f) })")


def browser():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        die("needs Playwright: pip install playwright pillow && playwright install webkit")
    return sync_playwright()


def changed(a, b):
    """Share of pixels that differ visibly between two screenshots."""
    from PIL import Image, ImageChops, ImageStat
    d = ImageChops.difference(Image.open(a).convert("RGB"), Image.open(b).convert("RGB"))
    return ImageStat.Stat(d.convert("L").point(lambda v: 255 if v > 24 else 0)).mean[0] / 255


def font(size):
    from PIL import ImageFont
    for p in ("/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def frame_sheet(out_dir, times):
    """The six frames in one image, which is what a judge sees for an entry."""
    from PIL import Image, ImageDraw
    cw, ch, gap = 800, 500, 8
    sheet = Image.new("RGB", (2 * cw + 3 * gap, 3 * ch + 4 * gap), (24, 24, 24))
    draw, f = ImageDraw.Draw(sheet), font(24)
    text = {"T1": f"T1 · as loaded, {times['T1']} s", "T2": f"T2 · after click + Enter, {times['T2']} s",
            "T3": f"T3 · {times['T3']} s", "K1": "K1 · after W/↑ held, D/→ tapped",
            "V1": "V1 · after drag", "V2": "V2 · after zoom in"}
    for i, k in enumerate(FRAMES):
        x, y = gap + (i % 2) * (cw + gap), gap + (i // 2) * (ch + gap)
        sheet.paste(Image.open(out_dir / f"{k}.png").convert("RGB").resize((cw, ch), getattr(Image, "Resampling", Image).LANCZOS), (x, y))
        draw.rectangle([x, y, x + draw.textlength(text[k], font=f) + 24, y + 38], fill=(24, 24, 24))
        draw.text((x + 12, y + 6), text[k], fill=(236, 236, 232), font=f)
    sheet.save(out_dir / "sheet.jpg", quality=88)


def capture_one(b, src, out_dir):
    """Open one page, let it run, and take the six frames every entry gets."""
    from PIL import Image, ImageStat
    out_dir.mkdir(parents=True, exist_ok=True)
    ctx = b.new_context(viewport={"width": VIEW[0], "height": VIEW[1]}, device_scale_factor=1)
    ctx.add_init_script(MUTE_JS)
    page = ctx.new_page()
    errors, hosts, times = [], set(), {}
    page.on("pageerror", lambda e: errors.append(str(e)[:300]))
    page.on("request", lambda r: hosts.add(r.url.split("/")[2]) if r.url.startswith("http") else None)

    def snap(k):
        try:
            page.screenshot(path=str(out_dir / f"{k}.png"))
        except Exception as e:  # a crashed page still gets a frame, a blank one
            errors.append(f"screenshot {k}: {str(e)[:120]}")
            Image.new("RGB", VIEW, (255, 255, 255)).save(out_dir / f"{k}.png")

    t0 = time.time()
    try:
        page.goto(src.resolve().as_uri(), wait_until="load", timeout=30000)
    except Exception as e:
        errors.append(f"load: {str(e)[:200]}")
    page.wait_for_timeout(3000)
    times["T1"] = round(time.time() - t0, 1)
    snap("T1")
    cx, cy = VIEW[0] // 2, VIEW[1] // 2
    fps = None
    try:
        page.mouse.click(cx, cy)  # start screens and audio gates want a click or a key
        page.keyboard.press("Enter")
        page.wait_for_timeout(1000)
        for k in ("T2", "T3"):
            times[k] = round(time.time() - t0, 1)
            snap(k)
            page.wait_for_timeout(450)
        fps = page.evaluate(FPS_JS)
        for key in ("KeyW", "ArrowUp"):
            page.keyboard.down(key)
        page.wait_for_timeout(1200)
        for key in ("KeyD", "ArrowRight"):
            page.keyboard.press(key)
        page.wait_for_timeout(300)
        for key in ("KeyW", "ArrowUp"):
            page.keyboard.up(key)
        snap("K1")
        page.mouse.move(cx, cy)
        page.mouse.down()
        page.mouse.move(cx + 320, cy - 60, steps=24)
        page.mouse.up()
        page.wait_for_timeout(500)
        snap("V1")
        page.mouse.move(cx, cy)
        for _ in range(2):
            page.mouse.wheel(0, -480)
            page.wait_for_timeout(150)
        page.wait_for_timeout(500)
        snap("V2")
    except Exception as e:
        errors.append(f"input: {str(e)[:120]}")
    for k in FRAMES:  # a page that died part-way still gets all six frames
        if not (out_dir / f"{k}.png").exists():
            times.setdefault(k, round(time.time() - t0, 1))
            snap(k)
    try:
        ui = " ".join(page.evaluate("document.body.innerText").split())
    except Exception:
        ui = ""
    ctx.close()

    frame_sheet(out_dir, times)
    anim = changed(out_dir / "T2.png", out_dir / "T3.png")
    spread = max(ImageStat.Stat(Image.open(out_dir / "T2.png").convert("RGB")).stddev)
    return {"errors": errors, "hosts": sorted(hosts), "fps": fps, "frame_times": times,
            "ui_text": NAMES.sub("[name removed]", ui)[:500],
            "animation_change": round(anim, 4),
            "keys_change": round(changed(out_dir / "T3.png", out_dir / "K1.png"), 4),
            "drag_change": round(changed(out_dir / "K1.png", out_dir / "V1.png"), 4),
            "zoom_change": round(changed(out_dir / "V1.png", out_dir / "V2.png"), 4),
            "auto": {"a1": not errors, "a2": spread > 3, "a3": anim > 0.001}}


def do_capture(task, force=False):
    out_root = CAPS / task
    idx_p = out_root / "index.json"
    idx = read_json(idx_p) if idx_p.exists() else {}
    todo = [m for m in entries(task)
            if force or idx.get(m, {}).get("sha256") != sha(SUBS / m / f"{task}.html") or not (out_root / m / "sheet.jpg").exists()]
    if todo:
        with browser() as p:
            b = p.webkit.launch()
            for m in todo:
                src = SUBS / m / f"{task}.html"
                idx[m] = dict(capture_one(b, src, out_root / m), sha256=sha(src),
                              renderer=f"playwright-webkit {b.version}", viewport=list(VIEW))
                r = idx[m]
                print(f"captured {m}: fps {r['fps']}, animates {r['auto']['a3']}, errors {len(r['errors'])}, loads from {r['hosts'] or 'nothing external'}")
            b.close()
        write_json(idx_p, idx)
    return idx


def cmd_capture(a):
    do_capture(a.task, a.force)


# ── blind rounds ─────────────────────────────────────────────────────────────

def judge_prompt(task, rb, labs, slot_dir, texts):
    fmt = "\n".join([
        "{",
        '  "images": [',
        "    {",
        f'      "label": "{labs[0]}",',
        '      "checklist": {' + ", ".join(f'"{c["id"]}": true|false' for c in rb["checklist"]) + "},",
        '      "scores": {' + ", ".join(f'"{d["id"]}": 0-10' for d in rb["dimensions"]) + "},",
        '      "note": "one sentence"',
        "    }",
        "  ],",
        '  "ranking": ["best label", "…", "worst label"]',
        "}",
    ])
    subs = {
        "PROMPT": "\n".join("> " + line for line in prompt_text(task).split("\n")),
        "N": str(len(labs)),
        "IMAGES": "\n".join(f"- {lab}: `{slot_dir / (lab + '.jpg')}`\n  on-screen text: “{texts[lab] or 'none'}”" for lab in labs),
        "CHECKLIST": "\n".join(f"- `{c['id']}` {c['text']}" for c in rb["checklist"]),
        "DIMENSIONS": "\n".join(f"- `{d['id']}` {d['name']}: {d['text']}" for d in rb["dimensions"]),
        "FORMAT": fmt,
    }
    text = (ROOT / "JUDGE.md").read_text(encoding="utf-8")
    for k, v in subs.items():
        text = text.replace("{{" + k + "}}", v)
    return text


def judge_schema(rb, labs):
    n = len(labs)
    items = [c["id"] for c in rb["checklist"]]
    dims = [d["id"] for d in rb["dimensions"]]
    return {
        "type": "object", "required": ["images", "ranking"],
        "properties": {
            "images": {"type": "array", "minItems": n, "maxItems": n, "items": {
                "type": "object", "required": ["label", "checklist", "scores", "note"],
                "properties": {
                    "label": {"type": "string", "enum": labs},
                    "checklist": {"type": "object", "required": items,
                                  "properties": {i: {"type": "boolean"} for i in items}},
                    "scores": {"type": "object", "required": dims,
                               "properties": {d: {"type": "integer", "minimum": 0, "maximum": 10} for d in dims}},
                    "note": {"type": "string"},
                }}},
            "ranking": {"type": "array", "minItems": n, "maxItems": n, "items": {"type": "string", "enum": labs}},
        },
    }


def cmd_round(a):
    ents = entries(a.task)
    if len(ents) < 2:
        die("a round needs at least two submissions")
    idx = do_capture(a.task)
    rb = rubric(a.task)
    rid = f"{1 + max([int(d.name) for d in ROUNDS.glob('[0-9]*') if d.is_dir()] or [0]):03d}"
    rdir = ROUNDS / rid
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(10 ** 9)
    rng = random.Random(seed)
    labs = labels(len(ents))
    key = {"round": rid, "task": a.task, "rubric_version": rb["version"], "date": today(), "seed": seed,
           "entries": {m: sha(SUBS / m / f"{a.task}.html") for m in ents}, "judges": []}
    jobs, seen = [], {}
    for model, role in [(m, "primary") for m in a.primary] + [(m, "cross") for m in a.cross] + [("human", "human")]:
        seen[model] = seen.get(model, 0) + 1
        slot = model if seen[model] == 1 else f"{model}-{seen[model]}"
        order = ents[:]
        rng.shuffle(order)  # every judge gets its own labelling, so label position cancels out
        sdir = rdir / "blind" / slot
        sdir.mkdir(parents=True, exist_ok=True)
        for lab, m in zip(labs, order):
            shutil.copyfile(CAPS / a.task / m / "sheet.jpg", sdir / f"{lab}.jpg")
            if role == "human":  # you get the live pages too
                shutil.copyfile(SUBS / m / f"{a.task}.html", sdir / f"{lab}.html")
        key["judges"].append({"slot": slot, "model": model, "role": role, "labels": dict(zip(labs, order))})
        if role != "human":
            texts = {lab: idx[m]["ui_text"] for lab, m in zip(labs, order)}
            (sdir / "PROMPT.md").write_text(judge_prompt(a.task, rb, labs, sdir, texts), encoding="utf-8")
            jobs.append({"slot": slot, "model": model, "claude_code": model in CC_ALIAS,
                         "agent_model": CC_ALIAS.get(model), "prompt_file": str(sdir / "PROMPT.md")})
    write_json(rdir / "key.json", key)
    script = run_script("judge.js", {"schema": judge_schema(rb, labs), "jobs": jobs}, rdir / "blind" / "judge-run.js")
    print(f"round {rid}: {len(ents)} entries, {len(jobs)} AI judges\nrun with the Workflow tool: scriptPath = {script}")


def judgment_problems(j, labs, rb):
    if not isinstance(j, dict) or not isinstance(j.get("images"), list):
        return ["no images list"]
    out = []
    if sorted(im.get("label") for im in j["images"]) != sorted(labs):
        out.append("images do not cover every label exactly once")
    if sorted(j.get("ranking") or []) != sorted(labs):
        out.append("ranking is not a permutation of the labels")
    for im in j["images"]:
        for c in rb["checklist"]:
            if not isinstance((im.get("checklist") or {}).get(c["id"]), bool):
                out.append(f"{im.get('label')}: checklist {c['id']} missing")
        for d in rb["dimensions"]:
            v = (im.get("scores") or {}).get(d["id"])
            if not isinstance(v, int) or not 0 <= v <= 10:
                out.append(f"{im.get('label')}: score {d['id']} missing or out of range")
    return out


def cmd_ingest(a):
    rdir = round_dir(a.round)
    key = read_json(rdir / "key.json")
    rb, labs = rubric(key["task"]), labels(len(key["entries"]))
    slots = {jd["slot"] for jd in key["judges"] if jd["role"] != "human"}
    raw = Path(a.file).read_text(encoding="utf-8")
    try:
        data = json.loads(raw)
    except ValueError:  # a model's last message: JSON wrapped in prose or a code fence
        start = raw.find("{")
        if start < 0:
            die(f"no JSON object in {a.file}")
        data, _ = json.JSONDecoder().raw_decode(raw[start:])
    if isinstance(data, dict) and "result" in data:  # the Workflow tool's output file
        data = data["result"]
    if isinstance(data, dict) and "images" in data:
        data = [{"slot": a.slot, "judgment": data}]
    elif isinstance(data, dict):
        data = [{"slot": k, "judgment": v} for k, v in data.items()]
    for it in data:
        slot, j = it.get("slot"), it.get("judgment")
        if slot not in slots:
            die(f"unknown judge slot {slot!r}; this round has {sorted(slots)}")
        problems = judgment_problems(j, labs, rb)
        if problems:
            die(f"{slot}: " + "; ".join(problems[:5]))
        write_json(rdir / "judgments" / f"{slot}.json", j)
        print(f"stored {slot}")


def cmd_human(a):
    j = read_json(a.file)
    rdir = round_dir(j.get("round") or a.round)
    key = read_json(rdir / "key.json")
    if sorted(j.get("ranking") or []) != labels(len(key["entries"])):
        die("ranking is not a permutation of this round's labels")
    write_json(rdir / "judgments" / "human.json", {"ranking": j["ranking"], "overall": j.get("overall") or {}})
    print(f"stored human judgment for round {rdir.name}")
    a.round = rdir.name
    cmd_score(a)


# ── scoring ──────────────────────────────────────────────────────────────────

def mean(xs):
    return sum(xs) / len(xs)


def fmt(x, nd=1):
    return "—" if x is None else (f"{x:.0f}" if float(x).is_integer() and nd == 0 else f"{x:.{nd}f}")


def kendall_w(rank_lists, ents):
    """Agreement between judges' rankings: 1 = identical order, 0 = unrelated."""
    m, n = len(rank_lists), len(ents)
    if m < 2 or n < 2:
        return None
    sums = [sum(r[e] for r in rank_lists) for e in ents]
    s = sum((x - mean(sums)) ** 2 for x in sums)
    return 12 * s / (m ** 2 * (n ** 3 - n))


def cmd_score(a):
    rdir = round_dir(a.round)
    key = read_json(rdir / "key.json")
    task, rid = key["task"], key["round"]
    rb = rubric(task)
    idx = read_json(CAPS / task / "index.json")
    ents = list(key["entries"])
    items = [c["id"] for c in rb["checklist"]]
    autos = [c["id"] for c in rb["auto"]]
    total = len(items) + len(autos)
    dims = [d["id"] for d in rb["dimensions"]]
    wc, wq = rb["weights"]["checklist"], rb["weights"]["quality"]

    per = {m: {} for m in ents}  # model -> judge slot -> scores
    ai, human, human_labels = [], None, {}
    for jd in key["judges"]:
        if jd["role"] == "human":
            human_labels = jd["labels"]
        p = rdir / "judgments" / f"{jd['slot']}.json"
        if not p.exists():
            continue
        j, to_model = read_json(p), jd["labels"]
        ranks = {to_model[lab]: i + 1 for i, lab in enumerate(j["ranking"])}
        if jd["role"] == "human":
            human = {"rank": ranks, "overall": {to_model[k]: v for k, v in (j.get("overall") or {}).items()}}
            continue
        ai.append(jd)
        for im in j["images"]:
            m = to_model[im["label"]]
            failed = [i for i in autos if not idx[m]["auto"][i]] + [i for i in items if not im["checklist"][i]]
            chk = 100 * (total - len(failed)) / total
            q = 10 * mean([im["scores"][d] for d in dims])
            per[m][jd["slot"]] = {"score": round(wc * chk + wq * q, 1), "passed": total - len(failed),
                                  "quality": round(q, 1), "dims": {d: im["scores"][d] for d in dims},
                                  "failed": failed, "rank": ranks[m], "note": im.get("note", "")}
    if not ai:
        die(f"round {rid} has no AI judgments yet: run the judge script, then `bench.py ingest`")
    prim = [jd["slot"] for jd in ai if jd["role"] == "primary"] or [ai[0]["slot"]]

    rows = []
    for m in ents:
        ps = [per[m][s] for s in prim if s in per[m]]
        every = [per[m][jd["slot"]] for jd in ai if jd["slot"] in per[m]]
        t = meta(m)["tasks"].get(task, {})
        rows.append({
            "model": m, "name": name_of(m), "harness": t.get("harness"), "effort": t.get("effort"),
            "notes": t.get("notes") or [], "kb": round((t.get("bytes") or 0) / 1024), "fps": idx[m]["fps"],
            "script_errors": idx[m]["errors"], "hosts": idx[m]["hosts"],
            "score": round(mean([p["score"] for p in ps]), 1),
            "passed": mean([p["passed"] for p in ps]),
            "quality": round(mean([p["quality"] for p in ps]), 1),
            "dims": {d: mean([p["dims"][d] for p in ps]) for d in dims},
            "judge_rank": mean([p["rank"] for p in ps]),
            "all_score": round(mean([p["score"] for p in every]), 1),
            "all_sd": round(statistics.stdev([p["score"] for p in every]), 1) if len(every) > 1 else None,
            "all_rank": round(mean([p["rank"] for p in every]), 2),
            "human_rank": human["rank"].get(m) if human else None,
            "human_overall": human["overall"].get(m) if human else None,
            "by_judge": per[m],
        })
    rows.sort(key=lambda r: (-r["score"], r["judge_rank"], r["all_rank"]))
    for i, r in enumerate(rows):
        r["place"] = i + 1

    rank_lists = [{m: per[m][jd["slot"]]["rank"] for m in ents} for jd in ai]
    selfs = []
    for jd in ai:
        if jd["model"] in per and jd["slot"] in per[jd["model"]]:
            mine = per[jd["model"]][jd["slot"]]
            others = [v for s, v in per[jd["model"]].items() if s != jd["slot"]]
            selfs.append({"judge": jd["slot"], "model": jd["model"], "self_rank": mine["rank"], "self_score": mine["score"],
                          "others_rank": round(mean([o["rank"] for o in others]), 2) if others else None,
                          "others_score": round(mean([o["score"] for o in others]), 1) if others else None})
    results = {"round": rid, "task": task, "rubric_version": rb["version"], "date": key["date"],
               "judges": [{k: jd[k] for k in ("slot", "model", "role")} for jd in ai],
               "human": bool(human), "kendall_w": kendall_w(rank_lists, ents), "self_judging": selfs, "entries": rows}
    write_json(rdir / "results.json", results)

    # contact sheets and gallery
    open_cards = [(CAPS / task / r["model"] / "T3.png", f"{r['place']} · {r['name']}",
                   f"{fmt(r['score'])} pts · checklist {fmt(r['passed'], 0)}/{total} · quality {fmt(r['quality'])}")
                  for r in rows]
    blind_cards = [(CAPS / task / m / "T3.png", lab, "") for lab, m in human_labels.items()]
    with browser() as p:
        b = p.webkit.launch()
        sheet(b, open_cards, rdir / "sheet.jpg", f"pelican-bench · round {rid}")
        sheet(b, blind_cards, rdir / "sheet-blind.jpg", f"pelican-bench · round {rid} · blind")
        b.close()
    gallery(rdir, rid, task, total, rows, human_labels, ai)

    # leaderboard
    jname = lambda jd: name_of(jd["model"]) + (" #" + jd["slot"].rsplit("-", 1)[1] if jd["slot"] != jd["model"] else "")
    L = [f"# Leaderboard · {task}", "",
         f"Round {rid} · {key['date']} · rubric v{rb['version']} · primary judge: "
         f"{', '.join(jname(jd) for jd in ai if jd['slot'] in prim)} · {len(ai)} AI judge{'s' if len(ai) > 1 else ''}"
         f"{' + human' if human else ''} · {next(iter(idx.values()))['renderer']}", "",
         f"![round {rid}](rounds/{rid}/sheet.jpg)", "",
         "| # | Model | Score | Checklist | " + " | ".join(d["name"] for d in rb["dimensions"]) + " | All judges | Human | Size | Via |",
         "|---|---|---|---|" + "---|" * len(dims) + "---|---|---|---|"]
    for r in rows:
        allj = fmt(r["all_score"]) + (f" ± {fmt(r['all_sd'])}" if r["all_sd"] is not None else "") + f" · rank {fmt(r['all_rank'], 2)}"
        hum = "—" if r["human_rank"] is None else f"#{r['human_rank']}" + (f" ({r['human_overall']}/10)" if r["human_overall"] else "")
        L.append(f"| {r['place']} | [{r['name']}](submissions/{r['model']}/{task}.html){' ⚠' if r['notes'] else ''} | **{fmt(r['score'])}** | {fmt(r['passed'], 0)}/{total} | "
                 + " | ".join(fmt(r["dims"][d], 0) for d in dims) + f" | {allj} | {hum} | {r['kb']} kB | {r['harness'] or '—'} |")
    L += ["", f"Score (0–100) = {wc:.0%} checklist ({total} yes/no items: {len(autos)} measured by the capture script, "
              f"{len(items)} answered by the judge) + {wq:.0%} quality (mean of {len(dims)} dimensions, 0–10 each), "
              "from the primary judge. “All judges” is the mean ± sd of that score over every AI judge, and their mean rank. "
              "One attempt per model and one round: treat gaps of a few points as noise.", ""]
    if any(r["notes"] for r in rows):
        L += ["⚠ static notes: " + "; ".join(f"{r['name']}: {', '.join(r['notes'])}" for r in rows if r["notes"]), ""]
    L += ["## Every judge", "", "Score (rank given). `*` marks a judge scoring its own entry.", "",
          "| Model | " + " | ".join(jname(jd) for jd in ai) + " |", "|---|" + "---|" * len(ai)]
    for r in rows:
        cells = []
        for jd in ai:
            v = r["by_judge"].get(jd["slot"])
            cells.append("—" if not v else f"{fmt(v['score'])} (#{v['rank']}){'*' if jd['model'] == r['model'] else ''}")
        L.append(f"| {r['name']} | " + " | ".join(cells) + " |")
    if results["kendall_w"] is not None:
        L += ["", f"Ranking agreement between AI judges (Kendall's W, 1 = same order): {results['kendall_w']:.2f}"]
    if any(s["others_rank"] is not None for s in selfs):
        L.append("")
    for s in selfs:
        if s["others_rank"] is not None:
            L.append(f"- {name_of(s['model'])} judging itself: rank #{s['self_rank']}, {fmt(s['self_score'])} pts; "
                     f"the other judges gave it rank {fmt(s['others_rank'], 2)}, {fmt(s['others_score'])} pts.")
    text_of = {c["id"]: c["text"] for c in rb["checklist"] + rb["auto"]}
    L += ["", "## What the primary judge saw", ""]
    for r in rows:
        v = r["by_judge"][prim[0]]
        L.append(f"- **{r['name']}** ({r['fps']} fps in the headless capture, not on a real GPU): {v['note']}" +
                 (f" Failed: {'; '.join(text_of[i].rstrip('.') for i in v['failed'])}." if v["failed"] else " Passed every checklist item."))
    (ROOT / "LEADERBOARD.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(f"{r['place']}. {r['name']:<22} {fmt(r['score']):>5}  checklist {fmt(r['passed'], 0)}/{total}  "
                    f"all-judge rank {fmt(r['all_rank'], 2)}" for r in rows))
    print(f"wrote LEADERBOARD.md, {rdir.relative_to(ROOT)}/results.json, sheet.jpg, sheet-blind.jpg, gallery.html")


def jpeg_uri(path, width=None):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    if width and im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), getattr(Image, "Resampling", Image).LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=86)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def sheet(b, cards, out, title):
    cols = 2 if len(cards) <= 4 else 3 if len(cards) <= 9 else 4
    cells = "".join(
        f'<div><img src="{jpeg_uri(p)}" style="display:block;width:640px;height:400px;border-radius:8px">'
        f'<div style="margin-top:10px;font-size:18px;font-weight:600">{html.escape(cap)}</div>'
        f'<div style="color:#999;font-size:14px">{html.escape(sub)}</div></div>' for p, cap, sub in cards)
    page = b.new_page(viewport={"width": cols * 640 + (cols - 1) * 20 + 56, "height": 600}, device_scale_factor=2)
    page.set_content(f'<!doctype html><html><body style="margin:0;background:#181818;color:#e6e6e6;'
                     f'font:16px -apple-system,Helvetica,Arial,sans-serif"><div style="padding:28px">'
                     f'<div style="font-size:22px;font-weight:600;margin-bottom:20px">{html.escape(title)}</div>'
                     f'<div style="display:grid;grid-template-columns:repeat({cols},640px);gap:24px 20px">{cells}</div>'
                     f'</div></body></html>')
    page.evaluate("Promise.all([...document.images].map(i => i.decode().catch(() => 0)))")
    page.screenshot(path=str(out), full_page=True, type="jpeg", quality=88)
    page.close()


def gallery(rdir, rid, task, total, rows, human_labels, ai):
    by_model = {r["model"]: r for r in rows}
    n = len(human_labels)
    cards = ""
    for lab, m in human_labels.items():
        cards += (f'<section class="card" data-label="{lab}"><div class="stage">'
                  f'<img src="{jpeg_uri(CAPS / task / m / "sheet.jpg", 1200)}" alt="Frames of entry {lab}"></div>'
                  f'<div class="meta"><div class="head"><span class="label">{lab}</span><span class="who"></span>'
                  f'<button class="btn live" data-src="blind/human/{lab}.html">Play live</button>'
                  f'<a class="tab" href="blind/human/{lab}.html" target="_blank" rel="noopener">open in a tab</a></div>'
                  f'<div class="row"><span class="k">Rank</span>' + "".join(f'<button class="chip rank" data-v="{i}">{i}</button>' for i in range(1, n + 1)) + '</div>'
                  f'<div class="row"><span class="k">Score</span>' + "".join(f'<button class="chip sc" data-v="{i}">{i}</button>' for i in range(1, 11)) + '</div>'
                  f'<div class="ai"></div></div></section>')
    reveal = {lab: {"name": by_model[m]["name"], "score": by_model[m]["score"], "place": by_model[m]["place"],
                    "all_rank": by_model[m]["all_rank"], "passed": by_model[m]["passed"],
                    "note": by_model[m]["by_judge"][next(jd["slot"] for jd in ai if jd["slot"] in by_model[m]["by_judge"])]["note"]}
              for lab, m in human_labels.items()}
    page = (GALLERY.replace("__ROUND__", rid).replace("__N__", str(n)).replace("__CARDS__", cards)
            .replace("__PROMPT__", html.escape(prompt_text(task)).replace("\n\n", "<br>"))
            .replace("__REVEAL__", base64.b64encode(json.dumps(reveal).encode()).decode())
            .replace("__META__", json.dumps({"round": rid, "task": task, "labels": list(human_labels), "items": total})))
    (rdir / "gallery.html").write_text(page, encoding="utf-8")


GALLERY = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>pelican-bench · round __ROUND__</title>
<style>
:root{color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:#181818;color:#e6e6e6;font:15px/1.5 -apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,sans-serif}
main{max-width:1640px;margin:0 auto;padding:36px 24px 96px}
h1{font-size:22px;font-weight:600;margin:0}
.sub{color:#999;margin:6px 0 14px;max-width:980px}
.bar{position:sticky;top:0;z-index:2;display:flex;gap:12px;align-items:center;padding:12px 0;margin-bottom:16px;background:#181818;border-bottom:1px solid #2c2c2c}
#status{color:#999;margin-right:auto}
.btn{font:inherit;color:#e6e6e6;background:#2a2a2a;border:1px solid #3a3a3a;border-radius:8px;padding:7px 14px;cursor:pointer}
.btn:hover{background:#333}
.btn:disabled{opacity:.4;cursor:default}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(620px,1fr));gap:20px}
.card{background:#202020;border:1px solid #2c2c2c;border-radius:10px;overflow:hidden}
.stage img{display:block;width:100%;height:auto;cursor:zoom-in}
.stage iframe{display:block;width:100%;aspect-ratio:16/10;border:0;background:#000}
.meta{padding:12px 14px 14px}
.head{display:flex;align-items:center;gap:12px}
.label{font-size:17px;font-weight:600}
.who{margin-right:auto}
.live{padding:4px 12px;font-size:13px}
.tab{color:#999;font-size:13px}
.row{display:flex;align-items:center;gap:6px;margin-top:8px;flex-wrap:wrap}
.k{width:48px;color:#999;font-size:13px}
.chip{font:inherit;font-size:13px;min-width:30px;padding:3px 0;color:#ccc;background:#2a2a2a;border:1px solid #3a3a3a;border-radius:6px;cursor:pointer}
.chip.on{background:#e6e6e6;color:#181818;border-color:#e6e6e6}
.ai{display:none;margin-top:10px;color:#999;font-size:13px}
.revealed .ai{display:block}
table{border-collapse:collapse;margin-top:28px;display:none}
.revealed table{display:table}
th,td{text-align:left;padding:6px 22px 6px 0;border-bottom:1px solid #2c2c2c}
th{color:#999;font-weight:500;font-size:13px}
#lb{position:fixed;inset:0;display:none;align-items:center;justify-content:center;background:rgba(0,0,0,.9);z-index:5;cursor:zoom-out}
#lb.on{display:flex}
#lb img{max-width:96vw;max-height:94vh;border-radius:6px}
</style></head><body><main>
<h1>pelican-bench · round __ROUND__</h1>
<p class="sub">__PROMPT__</p>
<p class="sub">__N__ models, one attempt each, never run before delivery; labels shuffled. Each card shows six captured frames; “Play live” runs the page itself. Rank them before you reveal.</p>
<div class="bar"><span id="status"></span><button class="btn" id="save" disabled>Save my judgment</button><button class="btn" id="reveal">Reveal models</button></div>
<div class="grid">__CARDS__</div>
<table><thead><tr><th>Model</th><th>Label</th><th>Judge score</th><th>Judge place</th><th>All-judge rank</th><th>Your rank</th></tr></thead><tbody id="rows"></tbody></table>
</main><div id="lb"><img alt=""></div>
<script>
const META = __META__, R = JSON.parse(atob("__REVEAL__"));
const $ = (s, r = document) => [...r.querySelectorAll(s)];
const rank = {}, overall = {}, poster = {};
let revealed = false, saved = false;
function paint() {
  $('.card').forEach(c => {
    const l = c.dataset.label;
    $('.rank', c).forEach(b => b.classList.toggle('on', rank[l] === +b.dataset.v));
    $('.sc', c).forEach(b => b.classList.toggle('on', overall[l] === +b.dataset.v));
  });
  const n = Object.keys(rank).length, done = n === META.labels.length;
  document.getElementById('save').disabled = !done;
  document.getElementById('status').textContent = saved
    ? `Saved to Downloads. Then run: python3 bench.py human ~/Downloads/pelican-bench-${META.round}-human.json`
    : done ? 'Ranking complete. Save it, then reveal.' : `Rank every entry, 1 = best (${n}/${META.labels.length}). Score 1–10 is optional.`;
  if (revealed) {
    document.getElementById('rows').innerHTML = META.labels.slice().sort((a, b) => R[a].place - R[b].place).map(l =>
      `<tr><td>${R[l].name}</td><td>${l}</td><td>${R[l].score.toFixed(1)}</td><td>#${R[l].place}</td><td>${R[l].all_rank.toFixed(2)}</td><td>${rank[l] ? '#' + rank[l] : '—'}</td></tr>`).join('');
  }
}
function stop(card) {
  const l = card.dataset.label;
  if (!poster[l]) return;
  card.querySelector('.stage').replaceChildren(poster[l]);
  delete poster[l];
  card.querySelector('.live').textContent = 'Play live';
}
document.addEventListener('click', e => {
  const chip = e.target.closest('button.chip'), live = e.target.closest('button.live'), lb = document.getElementById('lb');
  if (chip) {
    const l = chip.closest('.card').dataset.label, v = +chip.dataset.v;
    if (chip.classList.contains('rank')) {
      if (rank[l] === v) delete rank[l];
      else { for (const k in rank) if (rank[k] === v) delete rank[k]; rank[l] = v; }
    } else if (overall[l] === v) delete overall[l]; else overall[l] = v;
    saved = false;
    paint();
  } else if (live) {
    const card = live.closest('.card'), l = card.dataset.label, running = !!poster[l];
    $('.card').forEach(stop);  // one live WebGL page at a time
    if (!running) {
      const stage = card.querySelector('.stage'), f = document.createElement('iframe');
      poster[l] = stage.firstElementChild;
      f.src = live.dataset.src;
      stage.replaceChildren(f);
      live.textContent = 'Stop';
    }
  } else if (e.target.closest('.stage img')) { lb.firstChild.src = e.target.src; lb.classList.add('on'); }
  else if (e.target.closest('#lb')) lb.classList.remove('on');
});
document.addEventListener('keydown', e => { if (e.key === 'Escape') document.getElementById('lb').classList.remove('on'); });
document.getElementById('reveal').onclick = () => {
  revealed = true;
  document.body.classList.add('revealed');
  $('.card').forEach(c => {
    const r = R[c.dataset.label];
    c.querySelector('.who').textContent = r.name;
    c.querySelector('.ai').textContent = `Judge: ${r.score.toFixed(1)} pts, place #${r.place}, checklist ${r.passed}/${META.items}. ${r.note}`;
  });
  paint();
};
document.getElementById('save').onclick = () => {
  const ranking = META.labels.slice().sort((a, b) => rank[a] - rank[b]);
  const blob = new Blob([JSON.stringify({round: META.round, task: META.task, slot: 'human', ranking, overall}, null, 2)], {type: 'application/json'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `pelican-bench-${META.round}-human.json`;
  a.click();
  saved = true;
  paint();
};
paint();
</script></body></html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--task", default="pelican-allout")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("prompt"); s.add_argument("--out"); s.set_defaults(fn=cmd_prompt)
    s = sub.add_parser("jobs-draw"); s.add_argument("out_dir"); s.add_argument("models", nargs="+")
    s.add_argument("--effort", default="high"); s.set_defaults(fn=cmd_jobs_draw)
    s = sub.add_parser("add"); s.add_argument("model"); s.add_argument("file")
    for opt in ("name", "harness", "effort", "note", "date"):
        s.add_argument("--" + opt)
    s.add_argument("--replace", action="store_true"); s.set_defaults(fn=cmd_add)
    s = sub.add_parser("check"); s.set_defaults(fn=cmd_check)
    s = sub.add_parser("capture"); s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_capture)
    s = sub.add_parser("round"); s.add_argument("--primary", nargs="+", required=True)
    s.add_argument("--cross", nargs="*", default=[]); s.add_argument("--seed", type=int); s.set_defaults(fn=cmd_round)
    s = sub.add_parser("ingest"); s.add_argument("file"); s.add_argument("--slot"); s.add_argument("--round"); s.set_defaults(fn=cmd_ingest)
    s = sub.add_parser("human"); s.add_argument("file"); s.add_argument("--round"); s.set_defaults(fn=cmd_human)
    s = sub.add_parser("score"); s.add_argument("--round"); s.set_defaults(fn=cmd_score)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
