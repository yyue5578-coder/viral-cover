# 离线自检示例

本目录全部素材由纯代码矢量图形生成，不含任何真人照片或版权素材，用于在不导入视频的情况下快速验证 `render_cover.py`、内置字体与无头浏览器是否工作正常。

## 跑一遍

请复制到临时目录运行（避免在 Skill 目录内留下输出文件）：

```bash
cp -R . /tmp/viral-cover-check
python3 ../../scripts/render_cover.py /tmp/viral-cover-check/spec.json
```

看到 `"warnings": []` 并产出 `demo_cover.png` 与 `demo_cover_小图.png`，即表示安装成功。
