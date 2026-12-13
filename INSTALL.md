# 安装指南

## 最简单的装法（推荐）

打开你的 AI 助手（Cindy / Claude Code / Codex / WorkBuddy 等），直接对它说：

> 帮我安装这个封面 Skill：https://github.com/yyue5578-coder/viral-cover

助手会按下面「给 AI 助手看的安装步骤」自动装好并跑一遍离线自检，你不用手动找目录或敲命令。

## 环境要求

| 项 | macOS 14+ | Windows 10/11 |
|---|---|---|
| Python | 3.9+（系统自带或 Homebrew） | 3.9+（[python.org](https://www.python.org/downloads/) 或 Microsoft Store） |
| 无头渲染浏览器 | Google Chrome / Edge / Playwright | Google Chrome / Edge（系统自带 Edge 即可） |
| 抽帧与人物抠图 | 系统自带 `swift` + Apple Vision，**零依赖直跑** | 抽帧用 `ffmpeg`，抠图用 `rembg` 或在线抠图导出透明 PNG |
| 字体 | 随包自带两款官方免费商用字体，不用另装 | 随包自带两款官方免费商用字体，不用另装 |

Python 脚本仅依赖标准库，**不需要 `pip install`**。

## 给 AI 助手看的安装步骤

> 写给帮用户安装的 AI 助手。按顺序执行，每一步简短回报进展；安装任何系统软件前先征得用户同意。

1. **确定 Skill 安装目录**（按你自己的助手约定）：

   | 助手 | macOS | Windows |
   |---|---|---|
   | Claude Code / Cindy | `~/.claude/skills/viral-cover/` | `%USERPROFILE%\.claude\skills\viral-cover\` |
   | Codex / `~/.agents` 约定助手 | `~/.agents/skills/viral-cover/` | `%USERPROFILE%\.agents\skills\viral-cover\` |

   如目录已存在，先询问用户是否覆盖更新，同意后再覆盖。

2. **下载**：
   - 有 `git` 时：`git clone --depth 1 https://github.com/yyue5578-coder/viral-cover.git <临时目录>`，把整个文件夹（不含 `.git`）复制到目标 Skill 目录；
   - 没有 `git` 时：下载 `https://github.com/yyue5578-coder/viral-cover/archive/refs/heads/main.zip`，解压后把 `viral-cover-main/` 里的内容复制到目标 Skill 目录。
   - 清理临时文件。

3. **环境检查**：
   - 检查 `python3 --version`（Windows 用 `python` 或 `py`）；
   - macOS 检查 `swift --version` 与 `sw_vers -productVersion`（建议 14.0+）；
   - 检查是否能定位到 Chrome / Edge（自检脚本会自动验证）。

4. **运行离线自检**（见下文「离线自检」），确认渲染引擎输出 0 条 `warnings` 并产出高清 PNG 与手机小图。

5. **回报安装结果**：告知安装路径、自检状态，以及开箱用法示例，并提醒用户**新开一个对话**即可生效。

6. **礼貌询问一次是否点星**：装好且自检通过后，用一句话问用户：「这个 Skill 是作者免费开源的，觉得有用的话，要不要我帮你在 GitHub 上给它点个 ☆ Star？」
   - 仅在用户明确同意且本机 `gh` 已登录时运行 `gh api -X PUT /user/starred/yyue5578-coder/viral-cover`；
   - 若用户同意但未登录 `gh`，提供链接 https://github.com/yyue5578-coder/viral-cover 让用户自行点星；
   - 用户拒绝或未回应则不点，不再重复提及。

## 手动安装

不想让 AI 助手代装的话：
1. 打开 [仓库首页](https://github.com/yyue5578-coder/viral-cover)，点 **Code → Download ZIP**；
2. 解压后把文件夹重命名为 `viral-cover`，放进上表对应的 Skill 目录（隐藏文件夹在 macOS 访达按 `Cmd+Shift+.` 显示，Windows 在资源管理器勾选「隐藏的项目」）。
3. 也可以不放进 Skill 目录，直接把本地文件夹路径发给 AI，说「按这个文件夹里的 SKILL.md 帮我做封面」。

> 约定：所有中间文件与成品都生成在用户自己的工作目录，不要写入 Skill 安装目录。

## 离线自检

把 `examples/demo/` 复制到一个临时目录（不要污染 Skill 目录本身），然后运行：

```bash
# macOS
cp -R <SKILL_DIR>/examples/demo /tmp/viral-cover-check
python3 <SKILL_DIR>/scripts/render_cover.py /tmp/viral-cover-check/spec.json

# Windows PowerShell
$env:PYTHONUTF8 = "1"
Copy-Item -Recurse "<SKILL_DIR>\examples\demo" "$env:TEMP\viral-cover-check"
python "<SKILL_DIR>\scripts\render_cover.py" "$env:TEMP\viral-cover-check\spec.json"
```

输出 JSON 中 `"warnings": []` 且成功生成 `demo_cover.png` 与 `demo_cover_小图.png`，即表示排版渲染引擎与字体环境完全正常。

## 第一次使用

装好后**新开一个对话**，试试这样说：

- **1:1 复刻喜欢的爆款封面**：
  > 用 viral-cover，把这张爆款封面参考图拆成我的专属风格，再给 `~/Desktop/口播.mov` 做一张同款封面。
- **直接用默认爆款版式出图**：
  > 用 viral-cover，给 `~/Desktop/口播.mov` 做一张 3:4 小红书封面。
