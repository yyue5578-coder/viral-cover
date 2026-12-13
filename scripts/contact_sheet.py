#!/usr/bin/env python3
"""把候选帧拼成一张编号小图，方便一眼挑帧。
用法：python3 contact_sheet.py 输出.png 图1 图2 ... [--cols 4] [--ratio 9:16] [--labels 标签1,标签2,...]
      python3 contact_sheet.py 输出.png --rank rank.json [--top 12]   直接取打分最高的前 N 张
默认标签是 序号 + 时间（+ 人脸质量分）。"""
import os, sys, html, re, pathlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kc_chrome import screenshot

args = sys.argv[1:]
cols = 4; labels = None; ratio = 16 / 9
if '--cols' in args:
    i = args.index('--cols'); cols = int(args[i + 1]); del args[i:i + 2]
if '--ratio' in args:
    i = args.index('--ratio'); a_, b_ = args[i + 1].split(':'); ratio = float(b_) / float(a_); del args[i:i + 2]
if '--labels' in args:
    i = args.index('--labels'); labels = args[i + 1].split(','); del args[i:i + 2]
scores = {}
if '--rank' in args:
    i = args.index('--rank'); rank_path = args[i + 1]; del args[i:i + 2]
    top = 12
    if '--top' in args:
        j = args.index('--top'); top = int(args[j + 1]); del args[j:j + 2]
    import json
    rk = json.load(open(rank_path))[:top]
    rb = os.path.dirname(os.path.abspath(rank_path))
    args += [x['file'] if os.path.isabs(x['file']) else os.path.join(rb, x['file']) for x in rk]
    scores = {os.path.basename(x['file']): x['quality'] for x in rk}
out, imgs = args[0], args[1:]
if not imgs:
    sys.exit('没有图片')
cw = 1080 // cols
cells = []
for k, p in enumerate(imgs):
    m = re.search(r'f_0*([\d.]+)\.', os.path.basename(p))
    lab = labels[k] if labels and k < len(labels) else f'{k + 1}' + (f' · {float(m.group(1)):.1f}s' if m else '') + (f' · {scores[os.path.basename(p)]:.2f}' if os.path.basename(p) in scores else '')
    cells.append(f'<div class="c"><img src="{pathlib.Path(os.path.abspath(p)).as_uri()}"><b>{html.escape(lab)}</b></div>')
rows = (len(imgs) + cols - 1) // cols
ch = int(cw * ratio)
doc = f'''<!doctype html><meta charset="utf-8"><style>
body{{margin:0;background:#111;font:600 26px -apple-system,sans-serif}}
.g{{display:grid;grid-template-columns:repeat({cols},{cw}px)}}
.c{{position:relative;width:{cw}px;height:{ch}px;overflow:hidden;outline:2px solid #111}}
.c img{{width:100%;height:100%;object-fit:cover}}
.c b{{position:absolute;left:8px;top:8px;background:rgba(0,0,0,.72);color:#fff;padding:4px 10px;border-radius:8px}}
</style><div class="g">{''.join(cells)}</div>'''
tmp = out + '.html'
open(tmp, 'w', encoding='utf-8').write(doc)
screenshot(tmp, out, 1080, rows * ch)
os.remove(tmp)
print(out)
