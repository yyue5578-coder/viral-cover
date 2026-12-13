# 第三方内容与许可说明

本包内第三方资源的来源与许可清单。

## 字体

| 文件 | 名称 | 来源 / 出品 | 许可说明 |
|---|---|---|---|
| `assets/fonts/YSBTH.ttf` | 优设标题黑（YouSheBiaoTiHei） | 优设网（uisdc.com）× 字由 | 官方永久免费商用（允许个人与企业免费商用、随软件/视频/图片嵌入使用，不得单独出售字体文件） |
| `assets/fonts/PMZD.ttf` | 庞门正道标题体（PangMenZhengDao） | 庞门正道 × 13 位设计师 | 官方永久免费商用（允许全社会个人与企业免费商用，不得单独出售字体文件） |

> 本公开包**不包含任何需付费授权的商业字体**。如你在自定义的 `style.json` 中指向了本机安装的其他字体，请自行确认该字体的商用授权。

## 预览图与示例素材

- `assets/previews/workflow-overview.png` 与 `examples/demo/` 中的示例图片均由纯代码矢量图形生成，**不含任何真人出镜照片、不含第三方版权素材**。

## 系统框架与工具

- macOS 抽帧、质量打分与人物抠图脚本调用系统原生 `AVFoundation`、`Vision` 与 `CoreImage` 框架；
- 排版渲染通过用户本机已安装的 Google Chrome / Microsoft Edge / Playwright 无头浏览器完成，不随包分发浏览器二进制文件。
