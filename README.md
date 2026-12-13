# viral-cover · 1:1 复刻爆款封面 Skill

把你喜欢的**爆款封面样式 1:1 拆解成规则模板**，直接套到自己的口播视频或照片上，30 秒出高清 3:4 封面图（2160×2880 PNG + 手机预览小图 + 可改 HTML + 自动遮挡质检）。免费开源，作者：**吃token的皮卡秋**。

拒绝一眼假的纯 AI 封面：**保留真实原生画面质感**，只让 AI 帮你完成「拆解爆款版式 → 提炼封面标题 → 视频抽帧 / 精修底图 → 抠图加描边 → 排版与遮挡质检」这一整套耗时环节。

> **用之前先确认这三样：**
> 1. **一个能用 Skill 的 AI 助手**（Cindy / Claude Code / Codex / WorkBuddy 等）。
> 2. **已安装 Google Chrome 或 Microsoft Edge**（用于高清排版渲染，不用手动打开）。
> 3. **Python 3.9+**（只用标准库，不需要 `pip install`）。**macOS 14+ 原生零依赖支持自动抽帧与 Vision 抠图**；Windows 同样可用排版引擎（抽帧与抠图见下方说明）。

**安装：** 打开你的 AI 助手，对它说——

> 帮我安装这个封面 Skill：https://github.com/yyue5578-coder/viral-cover

觉得有用的话，点一下右上角的 **☆ Star**，让更多做自媒体的朋友看到。

![viral-cover 工作流示意](assets/previews/workflow-overview.png)

## 两种核心玩法

### 玩法一：刷到喜欢的爆款封面 → 1:1 复刻成你的专属模板
1. 把你刷到的爆款封面参考图发给 AI 助手，说：
   > 用 viral-cover，拆解这张爆款封面的版式，保存成我的专属风格，再给 `~/Desktop/口播.mov` 做一张同款封面。
2. AI 会自动拆解画幅、人物位置与描边、图层叠放（标题是否压头发后）、主副标题颜色/描边/对齐、标签与手绘特效，保存为本地可复用的 `styles/<风格名>.json`。
3. 以后做封面，只要说「用 `<风格名>` 给这条视频做封面」，直接按拆出来的比例 1:1 批量出图。

### 玩法二：直接扔口播视频 → 30 秒出爆款封面（内置默认版式）
不找参考图也能开箱即用，内置默认 3:4 爆款口播模板（`styles/default.json`）：
- **原图环境直出**：不换假背景、不整体压暗，保留真实口播原生感；
- **前景人物抠图 + 洁净白描边**（支持手张开时的「整手外轮廓描边」，不描进指缝）；
- **主标题压在头发后**：优设标题黑亮黄大字 + 立体描边投影，自动避让面部；
- **底部大字副标题 + 可选实锤标签 & 手绘特效**；
- **自动逐字遮挡质检 + 360px 手机小图预览**：确保在手机双列瀑布流里一眼看清。

## 视频同款「自然无 AI 味」出图思路

本 Skill 支持 3 种底图来源，按需任选：
1. **视频自动抽帧挑图（0 成本，最快）**：自动均匀抽帧 → Apple Vision 按人脸清晰度/睁眼/表情打分 → 拼编号图挑最佳帧直接出封面。
2. **抽帧 → 生图工具自然精修 → 回来抠图排版（效果最好）**：先从视频抽 1 张人脸清晰参考帧，发给即梦 / 豆包 / Nano Banana 等生图工具做暖光浅景深精修或换动作（附 [references/base-photo-prompt.md](references/base-photo-prompt.md) 通用提示词），拿回干净底图后再用本 Skill 抠图、加描边、排文字。既有自然实拍感，又没有 AI 乱码字。
3. **直接用已有照片或自建底图库**：拿现成人物照直接换文案、换风格批量出图。

## 怎么开始用

1. **安装**：对 AI 助手说「帮我安装这个封面 Skill：https://github.com/yyue5578-coder/viral-cover」（手动装与离线自检见 [INSTALL.md](INSTALL.md)）。
2. **新开一个对话**，把你的口播视频（以及可选的爆款参考图）交给 AI：
   > 用 viral-cover，参考 `爆款参考.jpg` 的版式，帮我给 `~/Desktop/口播.mov` 做一张 3:4 封面。
3. AI 会按流程依次完成：拆解版式 → 出 3 组标题让你选 → 选底图 → 抠图测量 → 渲染排版 → 自动与目测质检 → 交付高清 PNG 和可改 HTML。

## 平台与环境说明

| 能力 | macOS 14+ | Windows 10/11 |
|---|---|---|
| 1:1 复刻拆解 & `style.json` 模板管理 | 原生支持 | 原生支持 |
| 高清封面渲染 + 遮挡质检 + 手机小图（`render_cover.py`） | 原生支持（Chrome / Edge） | 原生支持（Chrome / Edge） |
| 视频抽帧与人脸质量打分（`frames.swift` / `rank.swift`） | 系统自带 Swift，零依赖 | 改用 `ffmpeg` 抽帧挑图 |
| 前景人物抠图与整手描边（`analyze.swift` / `handclose.swift`） | 系统自带 Apple Vision，零依赖 | 改用 `rembg` 或在线抠图提供透明底 PNG |

## 目录结构

```
viral-cover/
├── SKILL.md                  AI 助手核心工作流入口（模式 A 复刻 + 模式 B 直出）
├── README.md                 本文件
├── INSTALL.md                自动安装、手动安装与离线自检
├── CHANGELOG.md  VERSION     版本记录与当前版本号
├── LICENSE  THIRD_PARTY.md   许可协议与随包免费商用字体说明
├── agents/openai.yaml        Agent 元信息
├── assets/
│   ├── fonts/                YSBTH.ttf（优设标题黑）+ PMZD.ttf（庞门正道标题体），均为官方免费商用
│   └── previews/             工作流示意预览图（无真人照片）
├── styles/
│   ├── default.json          默认爆款口播 3:4 风格模板
│   └── example-red-bold.json 示例复刻风格模板（展示 style.json 结构）
├── references/
│   ├── clone-guide.md        1:1 复刻爆款封面 8 维拆解指南
│   ├── spec.md               spec.json 与 style.json 完整字段说明
│   ├── base-photo-prompt.md  可选：参考帧自然精修底图提示词模板
│   └── troubleshooting.md    常见问题排查
├── scripts/
│   ├── render_cover.py       参数化排版渲染与遮挡质检引擎（跨平台）
│   ├── kc_chrome.py          跨平台无头 Chrome / Edge 驱动
│   ├── contact_sheet.py      候选帧编号拼图
│   └── *.swift               macOS 14+ 原生抽帧、打分、Vision 抠图与整手描边
└── examples/demo/            纯矢量离线自检示例（不含真人照片，跑通即验证环境 OK）
```

## 许可

- 本仓库的代码、模板和文档采用 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.zh-hans)（署名—非商业性使用），详见 [LICENSE](LICENSE)。
  - **可以**免费使用、修改、分享，分享时请注明作者「吃token的皮卡秋」。
  - **用它做出来的封面图可以自由商用**：发小红书/抖音/B站、接广带货、给客户做封面收费都可以，封面里不需要标注本工具或作者。
  - **不可以**把本 Skill 本身拿去转卖、放进付费课程/付费社群/付费资料包，或包装成收费工具/插件。
- 随包字体 `YSBTH.ttf`（优设标题黑）与 `PMZD.ttf`（庞门正道标题体）均为官方永久免费商用字体，**不含任何需付费授权字体**，详见 [THIRD_PARTY.md](THIRD_PARTY.md)。

## 反馈

遇到问题先看 [references/troubleshooting.md](references/troubleshooting.md)。欢迎提 [Issue](https://github.com/yyue5578-coder/viral-cover/issues)，写明系统版本、AI 助手和具体报错。作者：吃token的皮卡秋。
