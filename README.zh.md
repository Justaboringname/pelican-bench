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

每次有新模型发布，X 上都会有人跑「鹈鹕骑自行车」：让模型用 Three.js 写一个可交互的 3D 场景，交一个 HTML 文件，然后录屏比谁的脚真的踩在踏板上。这个仓库把这件事固定下来：同一条提示词，每个模型一次机会，同样的方式实跑截帧，盲评打分，出一张排行榜。

结果见 [LEADERBOARD.md](LEADERBOARD.md)。

![最新一轮](rounds/001/sheet.jpg)

## 题目

提示词原样取自 [niaonao/pelecanus](https://github.com/niaonao/pelecanus)，也就是那个收了三十多个模型作品的画廊和不少 X 帖子用的那一条：

```text
使用 Three.js 创建一个精致、可交互的 3D 网页场景：一只鹈鹕正在骑自行车。

鹈鹕、自行车、环境、动画、灯光、摄像机和交互均通过程序实现。鹈鹕需要真实地骑自行车，并具有协调的腿部、脚踏、车轮和身体运动。

不要使用 SVG、2D Canvas、外部 3D 模型或预渲染动画。

最终输出一个可以直接在现代浏览器中运行的完整 HTML 文件。
```

准确文本在 [tasks/pelican-3d/PROMPT.txt](tasks/pelican-3d/PROMPT.txt)。模型一次写完，交付前不许运行或预览。

## 流程

```
tasks/pelican-3d/PROMPT.txt        每个模型拿到的同一条提示词
        │  一次机会,不许试跑
        ▼
submissions/<模型>/pelican-3d.html  (+ meta.json:工具、思考等级、日期)
        │  bench.py capture        无头 WebKit,1280×800,每个页面同样的操作
        ▼
captures/pelican-3d/<模型>/         六帧 + 帧率、报错、是否在动
        │  bench.py round          每个评审各拿一套打乱的 A、B、C……
        ▼
rounds/NNN/blind/<评审>/            评审只看得到截帧和评分表,看不到名字
        │  评审:一个主评模型、可选的交叉评审、你自己
        ▼
rounds/NNN/judgments/<评审>.json
        │  bench.py score
        ▼
LEADERBOARD.md · results.json · sheet.jpg · gallery.html
```

每个作品截同样的六帧：开场视角隔半秒连拍四张（T1–T4，用来看腿、曲柄、脚踏、车轮是不是真的在配合着动），鼠标拖拽之后一张（V1，看视角能不能转），滚轮放大之后一张（V2）。

## 打分

每个评审对每个作品填三样（[评分表](tasks/pelican-3d/rubric.json)、[评审规程](JUDGE.md)）：

- **是非题** 23 条。其中 3 条由截帧脚本直接测（页面有没有报错、画面是不是空白、会不会自己动）,20 条由评审看图回答（有没有辐条、有没有喉囊、T1–T4 每一帧里两只脚是不是都在脚踏上……）。
- **质量分** 五项，各 0–10：鹈鹕、自行车、骑行动作、场景、完成度。
- 整轮从好到差的**完整排名**。

总分（0–100）= 50% 是非题 + 50% 质量分，取主评的结果。排行榜同时列出其他评审给的分、评审之间的一致度（Kendall's W）、每个模型给自己那份打了多少，以及你的排名。

## 加一个模型

怎么把提示词送进去、把一个 HTML 拿出来都行，用的工具会记在结果旁边。

```bash
# 聊天或 API:粘贴提示词,把回复存成文件
python3 bench.py prompt | pbcopy
python3 bench.py add gpt-6.3-astra reply.txt --name "GPT-6.3 Astra" --harness chatgpt

# 命令行 agent:把带保存路径的提示词交给它
codex exec -m MODEL "$(python3 bench.py prompt --out /tmp/pb/answer.html)"
python3 bench.py add MODEL /tmp/pb/answer.html --name "…" --harness codex-cli
```

Claude 的模型走 Claude Code 的 Workflow 工具：`python3 bench.py jobs-draw OUT_DIR claude-opus-5-5 …` 会生成一个可直接运行的脚本，每个模型一个 agent。

`add` 不会覆盖已有作品：算数的是第一次。

## 评一轮

```bash
python3 bench.py round --primary claude-mythos-5-2 --cross claude-opus-5-5 claude-sonnet-5-5
# 用 Workflow 工具运行 rounds/NNN/blind/judge-run.js,然后:
python3 bench.py ingest <workflow 的输出文件>
python3 bench.py score
open -a Safari rounds/NNN/gallery.html      # 自己盲评:看截帧、点 Play live 实际玩,排完再揭晓
python3 bench.py human ~/Downloads/pelican-bench-NNN-human.json
```

每一轮都会用新的打乱顺序把全部作品重评一遍，所以新模型总是和旧模型在同一场里打分。

## 靠什么保证可比

- 提示词和评分表是带版本的文件，要改就升版本、全部重跑，不原地改。
- 一次机会，交付前不运行。模型看不到自己写的东西跑起来什么样。
- 所有作品用同一个浏览器、同样的时间点和同样的鼠标操作截帧。
- 评审拿到的是打乱的标签，每人一套，并被要求只按画面上看得见的打分。

## 它说明不了什么

每个模型只有一份作品，就是一个样本，差几分属于噪声。分数取决于评审模型，只能在同一轮里横向比。静态截帧看不出流畅度，所以要你自己点开玩一下。不同工具（聊天、API、命令行 agent）各有自己的系统提示词，这里只记录、不控制；Claude Code 的 Workflow 还会把触发这次运行的用户消息转给每个 agent。

## 环境

Python 3.9+,`pip install playwright pillow && playwright install webkit`。不少作品从 CDN 加载 Three.js，截帧时需要联网。

## 致谢

鹈鹕骑自行车最早是 Simon Willison 的 SVG 测试；Three.js 版的提示词来自 [niaonao/pelecanus](https://github.com/niaonao/pelecanus)。
