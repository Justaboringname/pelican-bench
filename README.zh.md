<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <img src="assets/hero-light.svg" width="100%" alt="pelican-bench：同一条提示词发给每个模型，一次机会，盲评，一张排行榜。">
</picture>

<br>

[![License: MIT](https://img.shields.io/badge/license-MIT-788c5d?style=flat-square)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-788c5d?style=flat-square)
![Three.js pelican test](https://img.shields.io/badge/benchmark-Three.js%20pelican-d97757?style=flat-square)

[English](README.md) · **简体中文**

</div>

## 这是什么

每次有新模型发布，X 上都会有人丢给它一句话：「生成一个鹈鹕骑自行车的 3D 页面，尽可能把你所有的能力全部都用上」，让它自己干，然后晒成品。有的只是一只鸟骑着车，有的是带天气、多机位和成就系统的完整游戏。这个仓库把这件事固定下来：同一句话，每个模型在同样的规则下只有一次机会，同样的方式实跑截帧，盲评打分，出一张排行榜。

结果见 [LEADERBOARD.md](LEADERBOARD.md)。

![最新一轮](rounds/001/sheet.jpg)

## 题目

一句话，和网上流传的一字不差（[帖子](https://x.com/interjc/status/2102669018897522755)、[仓库](https://github.com/yhyu13/opus55-3d-games)），只去掉了「上传到 CDN」那半句：

```text
生成一个鹈鹕骑自行车的 3D 页面，尽可能把你所有的能力全部都用上.
```

准确文本在 [tasks/pelican-allout/PROMPT.txt](tasks/pelican-allout/PROMPT.txt)。

模型能做什么对所有人都一样，由 `python3 bench.py prompt --out PATH` 打印出来：交付一个 HTML 文件；库可以从公共 CDN 加载，其余内容都必须用代码生成；可以用发给它的[预览工具](preview.py)（无头浏览器截图加脚本报错）反复运行、查看、修改；不许上网搜索，不许安装软件包，不许动自己目录以外的东西。

## 流程

```
tasks/pelican-allout/PROMPT.txt     每个模型拿到的同一句话
        │  一次机会；模型可以自己试跑和修改
        ▼
submissions/<模型>/pelican-allout.html  (+ meta.json：工具、思考等级、日期)
        │  bench.py capture        无头 WebKit，1280×800，每个页面同样的操作
        ▼
captures/pelican-allout/<模型>/     六帧 + 帧率、脚本报错、屏幕上的文字
        │  bench.py round          每个评审各拿一套打乱的 A、B、C……
        ▼
rounds/NNN/blind/<评审>/            评审只看得到截帧和评分表，看不到名字
        │  评审：一个主评模型、可选的交叉评审、你自己
        ▼
rounds/NNN/judgments/<评审>.json
        │  bench.py score
        ▼
LEADERBOARD.md · results.json · sheet.jpg · gallery.html
```

每个作品截同样的六帧：刚打开时一张（T1）；点击页面并按回车之后隔半秒两张（T2、T3，用来看腿、曲柄、车轮是不是配合着动）；按住 W 和 ↑、再点一下 D 和 → 之后一张（K1）；鼠标拖拽之后一张（V1）；滚轮放大之后一张（V2）。

## 打分

每个评审对每个作品填三样（[评分表](tasks/pelican-allout/rubric.json)、[评审规程](JUDGE.md)）：

- **是非题** 23 条。其中 3 条由截帧脚本直接测（有没有脚本报错、画面是不是空白、会不会自己动），20 条由评审看图回答，分自行车、鹈鹕、骑行、场景、交互、有无破损几组。
- **质量分** 六项，各 0–10：鹈鹕、自行车、骑行动作、场景、野心、完成度。
- 整轮从好到差的**完整排名**。

总分（0–100）= 50% 是非题 + 50% 质量分，取主评的结果。排行榜同时列出其他评审给的分、评审之间的一致度（Kendall's W）、每个模型给自己那份打了多少，以及你的排名。

## 加一个模型

让 agent 自己来参赛或评审（比如 Codex），照 [AGENTS.md](AGENTS.md) 做：参赛和评审都另起一个全新的进程，看不到这个仓库、评分表和别人的作品。

```bash
# 命令行 agent：先布置一个目录（提示词 + 规则 + 预览工具），再交给它
codex exec -m MODEL "$(python3 bench.py prompt --out /tmp/pb/MODEL/pelican-allout.html)"
python3 bench.py add MODEL /tmp/pb/MODEL/pelican-allout.html --name "…" --harness codex-cli --effort xhigh

# 聊天或 API，单次回复：粘贴原始提示词，把回复存成文件
python3 bench.py prompt | pbcopy
python3 bench.py add MODEL reply.txt --name "…" --harness chat
```

Claude 的模型走 Claude Code 的 Workflow 工具：`python3 bench.py jobs-draw OUT_DIR claude-opus-5-5 … --effort xhigh` 会生成一个可直接运行的脚本，每个模型一个 agent。

`add` 不会覆盖已有作品：算数的是第一次。每个结果旁边都记着用的工具和思考等级，因为单次回复和能自己试跑的 agent 不是同一场比赛。

## 评一轮

```bash
python3 bench.py round --primary claude-mythos-5-2 --cross claude-opus-5-5 claude-sonnet-5-5
# 用 Workflow 工具运行 rounds/NNN/blind/judge-run.js，然后：
python3 bench.py ingest <workflow 的输出文件>
python3 bench.py score
open -a Safari rounds/NNN/gallery.html      # 自己盲评：看截帧、点 Play live 实际玩，排完再揭晓
python3 bench.py human ~/Downloads/pelican-bench-NNN-human.json
```

每一轮都会用新的打乱顺序把全部作品重评一遍，所以新模型总是和旧模型在同一场里打分。

## 靠什么保证可比

- 提示词和评分表是带版本的文件，要改就升版本、全部重跑，不原地改。
- 一次机会，同一套规则，所有模型用同一个预览工具。
- 所有作品用同一个浏览器、同样的时间点和同样的操作截帧。
- 评审拿到的是打乱的标签，每人一套，并被要求只按画面上看得见的打分。

## 它说明不了什么

每个模型只有一份作品，就是一个样本，差几分属于噪声。分数取决于评审模型，只能在同一轮里横向比。六张静态截帧看不出一个游戏玩起来怎么样，所以要你自己点开玩。不同工具各有自己的系统提示词，这里只记录、不控制；Claude Code 的 Workflow 还会把触发这次运行的用户消息转给每个 agent。

## 环境

Python 3.9+，`pip install playwright pillow && playwright install webkit`。不少作品从 CDN 加载 Three.js，截帧时需要联网。

## 致谢

鹈鹕骑自行车最早是 Simon Willison 的 SVG 测试。这句 3D 提示词来自 [@interjc 的帖子](https://x.com/interjc/status/2102669018897522755)，[yhyu13/opus55-3d-games](https://github.com/yhyu13/opus55-3d-games) 用的也是它。
