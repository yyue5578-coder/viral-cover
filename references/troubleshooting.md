# 常见问题排查

## 1. 找不到无头 Chrome / Edge

`kc_chrome.py` 会按顺序自动寻找：
- 环境变量 `VIRAL_COVER_CHROME` 指定的浏览器路径；
- Playwright 缓存里的 `chromium_headless_shell`；
- 系统默认路径的 Google Chrome、Microsoft Edge 或 Chromium。

如果你把 Chrome 装在了自定义位置，运行前指定环境变量即可：
- macOS：`export VIRAL_COVER_CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"`
- Windows PowerShell：`$env:VIRAL_COVER_CHROME="C:\Program Files\Google\Chrome\Application\chrome.exe"`

## 2. 第二行主标题有字被头发挡得认不出

打开成品图或裁出标题区域放大检查：
- 优先在 `spec.json` 里增加 `"shiftR": 25`（每次加 20–30），把靠右那行再往右移一点，确保最后一个字不超出画面；
- 或者把 `headTop` 略微调大（例如从 `0.20` 调到 `0.23`），让人物整体往下挪一点。

## 3. 成品右下角露出 AI 生图工具水印

不要拿副标题硬盖一半，用以下两种方法任选其一彻底裁出：
- 调大 `headTop`（例如 `0.22` → `0.25`），让人物和底图整体往下挪，把右下角水印挤出底边；
- 调大 `scale`（例如 `1.0` → `1.08`），略微放大底图让右下角出框（同时检查不要切到手指或压到下巴）。

## 4. 手指分开时，白描边描进了每条指缝里

在 `spec.json` 里加上 `handClose`：
```json
"handClose": {
  "radius": 60,
  "boxes": [[x, y, w, h]]
}
```
坐标是**原图像素**（左上为原点）。框的上沿要比指尖多留约 80px，盖住手和头发之间的空隙，避免填平后的白边出现水平截断台阶。

## 5. `analyze.swift` 报错或 macOS 版本不够

`VNGenerateForegroundInstanceMaskRequest` 需要 **macOS 14（Sonoma）及以上**。如果系统版本低于 macOS 14，或在 Windows 上使用：
- 抽帧改用 `ffmpeg`；
- 人物抠图改用 Python `rembg` 或任意在线抠图工具导出与原图同尺寸的透明底 PNG（`base_cut.png`），配合 `base.json` 仍可正常使用 `render_cover.py` 的全部排版、风格复刻与质检功能。

## 6. 字体缺字怎么办

`YSBTH.ttf`（优设标题黑）与 `PMZD.ttf`（庞门正道标题体）覆盖绝大多数常用汉字，极个别生僻字可能会回退到系统黑体。遇到缺字时，可以换一个常见同义词，或在 `style.json` 里把 `font` 指向你本地已安装的免费商用大字库字体（如思源黑体）。
