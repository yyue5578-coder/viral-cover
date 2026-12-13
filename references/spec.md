# spec.json 与 style.json 字段说明

`render_cover.py` 读取 `spec.json`（可选引用 `style.json`）。所有相对路径默认按 `spec.json` 所在目录解析。

## 一、`spec.json` 最小示例

```json
{
  "style": "default",
  "image": "base.png",
  "cutout": "base_cut.png",
  "analysis": "base.json",
  "position": "center",
  "main": "爆款封面/自动生成！",
  "sub": "30秒出图自然无AI味",
  "out": "爆款封面自动生成.png"
}
```

## 二、`spec.json` 完整示例（带复刻风格、标签与特效）

```json
{
  "style": "../styles/my-viral-style.json",
  "image": "base.png",
  "cutout": "base_cut.png",
  "analysis": "base.json",
  "position": "center",
  "main": "爆款封面/[[一比一]]复刻",
  "sub": "扔视频就行30秒出图",
  "tags": [
    {"text": "免费开源", "style": "pill-yellow", "anchor": "right-mid"},
    {"text": "扔视频就行", "style": "pill-dark", "anchor": "right-low"}
  ],
  "effect": {"type": "keyword"},
  "out": "爆款封面一比一复刻.png"
}
```

## 三、`spec.json` 字段表

| 字段 | 必填 | 说明 |
|---|---|---|
| `image` | 是 | 底图：视频截图、生图精修图或实拍照片 |
| `cutout` | 否 | 人物透明底抠图 PNG（`style.person.enableCutout=true` 时必填） |
| `analysis` | 是 | `analyze.swift`（或兼容脚本）输出的 JSON（见文末格式） |
| `style` | 否 | 风格名（如 `"default"`、`"example-red-bold"`）、`style.json` 路径，或直接内联对象 |
| `main` | 是 | 主标题。`/` 表示换行；`[[词]]` 标记关键词，供 `keyword` / `underline` / `circle` 特效使用 |
| `sub` | 否 | 副标题，单行 |
| `position` | 否 | `center`（默认）/ `left` / `right`，覆盖风格里的默认人物位置 |
| `out` | 否 | 输出 PNG 路径，默认 `cover.png` |
| `tags` | 否 | 最多 2 个，每项为 `{text, style, anchor 或 at, rotate, size}` |
| `effect` | 否 | 最多 1 个特效，见下文 |
| `debug` | 否 | 设为 `true` 时画出绿色虚线人脸保护框，仅调试用 |

### 常用微调字段（覆盖当前单张封面）

| 字段 | 默认 | 作用 |
|---|---|---|
| `headTop` | 0.20 | 头顶距画面顶部的比例；需要下移裁掉底图右下角水印或给两行大字留空间时可调大（如 `0.24`） |
| `scale` | 1.0 | 底图缩放倍率（底图宽 = 画布宽 × scale）；放大也可裁掉边缘水印或补满画布 |
| `offsetX` | 0 | 在 `position` 基础上左右微调（像素） |
| `shiftR` | 0 | 主标题第二行（靠右时）向右挪动的像素数；第二行有字被头发挡到认不出时每次加 20–30 |
| `brighten` | 无 | 整体提亮倍率（如 `1.25`–`1.40`），仅底图偏暗时使用 |
| `outline` | 见风格 | 临时覆盖描边，如 `{"color":"#FFF8E0","width":8,"glow":"#FFE3A0","glowBlur":42,"glowOpacity":0.9}` |
| `handClose` | 无 | 整手描边（仅 macOS），如 `{"radius":60,"boxes":[[x,y,w,h]]}`，框住张开的手，框上沿多留约 80px |

## 四、标签样式（`tags[].style`）

共支持 7 种样式：`pill-dark`（深色胶囊）、`pill-yellow`（亮色粗边胶囊）、`sticker`（亮色贴纸）、`sticker-dark`（深色贴纸）、`stamp`（圆形印章）、`bubble`（对话气泡）、`tape`（白底标签）。

- `anchor` 可选：`left-high` / `left-mid` / `left-low` / `right-high` / `right-mid` / `right-low`，也可用 `at: [x, y]` 精确定位。
- 如果预设位置碰到了人脸或标题，脚本会在附近自动搜索最近空位；实在放不下会写入 `warnings`。

## 五、特效（`effect`）

| 写法 | 效果 |
|---|---|
| `{"type": "keyword", "color": "#FFFFFF"}` | 将主标题 `[[ ]]` 中的关键词切换为高亮色（默认读取 `style.main.keywordColor`） |
| `{"type": "underline", "target": "kw"}` | 在目标下方画一条手绘下划线（位于人物下层） |
| `{"type": "circle", "target": "tag1"}` | 用手绘圆圈圈住目标 |
| `{"type": "arrow", "from": "tag1", "to": [x, y]}` | 从起点画弯曲手绘箭头指向终点 |

目标支持：`kw`、`main1`、`main2`、`sub`、`tag1`、`tag2`、`[x, y]`、`[x, y, w, h]`。

## 六、`style.json` 结构（复刻风格模板）

`style.json` 允许只写需要修改的字段，未写字段自动继承默认配置。示例可参考 `styles/default.json` 与 `styles/example-red-bold.json`：

- `canvas`：`width`（默认 1080）、`height`（默认 1440）、`margin`（默认 45）、`dpr`（默认 2，输出 2160×2880）。
- `shade`：`top`、`bottom`（CSS 渐变字符串或 `"none"`）。
- `person`：`headTop`、`scale`、`position`、`offsetX`、`enableCutout`、`textBehindHead`、`outline`（`color`/`width`/`shadowOpacity`/`shadowBlur`/`shadowOffsetY`/`glow`/`glowBlur`/`glowOpacity`）。
- `main`：`font`、`color`、`strokeColor`、`strokeWidthEm`、`shadow`、`maxSize1`、`maxSize2`、`minSize`、`lineGapEm`、`top2`、`align`（如 `["L","R"]` 或 `["C","C"]`）、`letterSpacing`、`keywordColor`、`italic`。
- `sub`：`font`、`color`、`strokeColor`、`strokeWidthEm`、`shadow`、`maxSize`、`minSize`、`bottom`、`align`、`letterSpacing`；若副标题带胶囊底框，填 `pillBg`、`pillColor`、`pillRadius`、`pillPadding`、`pillBorder`。
- `tag`：`font`、`size`、`darkBg`、`darkColor`、`accentBg`、`accentColor`、`accentBorder`。
- `effect`：`color`。

## 七、`analysis`（`base.json`）格式

macOS 下由 `analyze.swift` 自动生成；Windows / 自定义抠图可按此结构提供：

```json
{
  "w": 1536,
  "h": 2048,
  "headTop": 420,
  "person": [180, 420, 1360, 2048],
  "face": [520, 540, 480, 620],
  "grid": {
    "cell": 9,
    "rows": ["0000...", "0011..."]
  }
}
```

其中 `grid` 为可选的人物像素占位粗网格（`1` 表示人物前景、`0` 表示背景），用于在 `textBehindHead=true` 时计算主标题逐字遮挡率。
