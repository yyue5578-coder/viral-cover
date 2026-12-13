#!/usr/bin/env python3
"""viral-cover 参数化排版渲染引擎：spec.json (+ style.json) → 高清封面 PNG + 手机小图 + 可改 HTML + 质检报告。

用法：python3 render_cover.py spec.json
字段说明见 references/spec.md。spec 里的相对路径按 spec.json 所在目录解析。
"""
import copy
import html as H
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from kc_chrome import dump_dom, screenshot  # noqa: E402

FONTS_DIR = os.path.join(SKILL_ROOT, 'assets', 'fonts')
STYLES_DIR = os.path.join(SKILL_ROOT, 'styles')

DEFAULT_STYLE = {
    'name': 'default',
    'canvas': {
        'width': 1080,
        'height': 1440,
        'margin': 45,
        'dpr': 2,
    },
    'shade': {
        'top': 'linear-gradient(180deg,rgba(0,0,0,.08) 0,rgba(0,0,0,0) 16%)',
        'bottom': 'none',
    },
    'person': {
        'headTop': 0.20,
        'scale': 1.0,
        'position': 'center',
        'offsetX': 0,
        'enableCutout': True,
        'textBehindHead': True,
        'outline': {
            'color': '#FFFFFF',
            'width': 7,
            'shadowOpacity': 0.40,
            'shadowBlur': 14,
            'shadowOffsetY': 10,
        },
    },
    'main': {
        'font': 'YSBTH.ttf',
        'color': '#FDFFA7',
        'strokeColor': '#2A1D0E',
        'strokeWidthEm': 0.044,
        'shadow': '0 4px 0 rgba(40,28,10,.55),0 10px 26px rgba(0,0,0,.55)',
        'maxSize1': 220,
        'maxSize2': 180,
        'minSize': 130,
        'lineGapEm': -0.0333,
        'top2': 6,
        'align': ['L', 'R'],
        'letterSpacing': '.01em',
        'keywordColor': '#FFFFFF',
        'italic': False,
    },
    'sub': {
        'font': 'PMZD.ttf',
        'color': '#FFFFFF',
        'strokeColor': '#1C1712',
        'strokeWidthEm': 0.036,
        'shadow': '0 4px 0 rgba(0,0,0,.4),0 10px 28px rgba(0,0,0,.55)',
        'maxSize': 165,
        'minSize': 110,
        'bottom': 52,
        'align': 'center',
        'letterSpacing': '.02em',
        'pillBg': None,
        'pillColor': None,
        'pillRadius': 999,
        'pillPadding': '.18em .52em .22em',
        'pillBorder': None,
    },
    'tag': {
        'font': 'PMZD.ttf',
        'size': 64,
        'darkBg': '#17130D',
        'darkColor': '#FDFFA7',
        'accentBg': '#FDFFA7',
        'accentColor': '#17130D',
        'accentBorder': '#17130D',
    },
    'effect': {
        'color': '#FF3B30',
    },
}

ANCHOR_X = {'left': 0.36, 'center': 0.50, 'right': 0.64}


def deep_merge(base, override):
    out = copy.deepcopy(base)
    if not isinstance(override, dict):
        return out
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def uri(p):
    return pathlib.Path(os.path.abspath(p)).as_uri()


def resolve_font(font_spec, base_dir, fallback):
    if not font_spec:
        font_spec = fallback
    candidates = [
        font_spec if os.path.isabs(font_spec) else os.path.join(base_dir, font_spec),
        os.path.join(FONTS_DIR, font_spec),
        os.path.join(FONTS_DIR, fallback),
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return uri(c)
    return ''


def load_style(spec, base_dir):
    style = copy.deepcopy(DEFAULT_STYLE)
    st = spec.get('style')
    if isinstance(st, dict):
        style = deep_merge(style, st)
    elif isinstance(st, str) and st.strip():
        s_name = st.strip()
        candidates = [
            s_name if os.path.isabs(s_name) else os.path.join(base_dir, s_name),
            os.path.join(base_dir, 'styles', s_name),
            os.path.join(base_dir, 'styles', s_name + '.json'),
            os.path.join(STYLES_DIR, s_name),
            os.path.join(STYLES_DIR, s_name + '.json'),
        ]
        loaded = None
        for c in candidates:
            if os.path.exists(c) and os.path.isfile(c):
                with open(c, encoding='utf-8') as f:
                    loaded = json.load(f)
                break
        if loaded is None:
            sys.exit(f'找不到样式文件：{s_name}（检查相对路径或 styles/ 目录）')
        style = deep_merge(style, loaded)

    # 兼容 spec 顶层直接覆盖常用字段
    if 'headTop' in spec:
        style['person']['headTop'] = spec['headTop']
    if 'scale' in spec:
        style['person']['scale'] = spec['scale']
    if 'position' in spec:
        style['person']['position'] = spec['position']
    if 'offsetX' in spec:
        style['person']['offsetX'] = spec['offsetX']
    if 'mainMax1' in spec:
        style['main']['maxSize1'] = spec['mainMax1']
    if 'mainMax2' in spec:
        style['main']['maxSize2'] = spec['mainMax2']
    if 'mainMin' in spec:
        style['main']['minSize'] = spec['mainMin']
    if 'lineGapEm' in spec:
        style['main']['lineGapEm'] = spec['lineGapEm']
    if 'mainTop2' in spec:
        style['main']['top2'] = spec['mainTop2']
    if 'align' in spec:
        style['main']['align'] = spec['align']
    if 'mainFont' in spec:
        style['main']['font'] = spec['mainFont']
    if 'subFont' in spec:
        style['sub']['font'] = spec['subFont']
    if 'subMax' in spec:
        style['sub']['maxSize'] = spec['subMax']
    if 'subMin' in spec:
        style['sub']['minSize'] = spec['subMin']
    if 'tagSize' in spec:
        style['tag']['size'] = spec['tagSize']
    if 'outline' in spec and isinstance(spec['outline'], dict):
        style['person']['outline'] = deep_merge(style['person']['outline'], spec['outline'])
    return style


def count_chars(s):
    s = s.replace('[[', '').replace(']]', '').replace(' ', '')
    return sum(0.55 if re.match(r'[A-Za-z0-9]', c) else 1 for c in s)


def main_html(text):
    out = []
    for line in text.split('/'):
        esc = H.escape(line)
        esc = re.sub(r'\[\[(.+?)\]\]', r'<span class="kw">\1</span>', esc)
        out.append(f'<div class="ln"><span>{esc}</span></div>')
    return ''.join(out)


def make_thumb(html_path, out_png, thumb_png, cw, ch):
    if sys.platform == 'darwin' and shutil.which('sips'):
        r = subprocess.run(['sips', '--resampleWidth', '360', out_png, '--out', thumb_png], capture_output=True)
        if r.returncode == 0 and os.path.exists(thumb_png):
            return
    # 跨平台 fallback：用无头浏览器按 360px 宽直接渲染缩略图
    scale = 360.0 / cw
    th = max(1, round(ch * scale))
    tmp_html = thumb_png + '.tmp.html'
    with open(tmp_html, 'w', encoding='utf-8') as f:
        f.write(
            f'<!doctype html><html><body style="margin:0;overflow:hidden;width:360px;height:{th}px">'
            f'<img src="{uri(out_png)}" style="width:360px;height:{th}px;display:block"></body></html>'
        )
    try:
        screenshot(tmp_html, thumb_png, 360, th, dpr=1)
    finally:
        if os.path.exists(tmp_html):
            os.remove(tmp_html)


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print(__doc__)
        sys.exit(0)

    spec_path = os.path.abspath(sys.argv[1])
    base = os.path.dirname(spec_path)
    with open(spec_path, encoding='utf-8') as f:
        spec = json.load(f)
    P = lambda p: p if os.path.isabs(p) else os.path.join(base, p)

    style = load_style(spec, base)
    canvas = style['canvas']
    CW = int(canvas['width'])
    CH = int(canvas['height'])
    M = int(canvas['margin'])
    DPR = int(canvas.get('dpr', 2))

    with open(P(spec['analysis']), encoding='utf-8') as f:
        ana = json.load(f)

    out_png = P(spec.get('out', 'cover.png'))
    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
    stem = os.path.splitext(out_png)[0]
    warnings = []

    p_cfg = style['person']
    m_cfg = style['main']
    s_cfg = style['sub']
    t_cfg = style['tag']

    # ---- 人物位置：头顶固定在 headTop，按 position 左中右摆放 ----
    W, Hh = ana['w'], ana['h']
    scale = float(p_cfg['scale'])
    pos = p_cfg['position']
    offset_x = float(p_cfg.get('offsetX', 0))
    head_top = float(p_cfg['headTop'])

    D = CW * scale
    r = D / W
    dispH = Hh * r
    top = head_top * CH - ana['headTop'] * r
    x0, _, x1, _ = ana['person']
    face = ana.get('face')
    cx_img = face[0] + face[2] / 2 if face else (x0 + x1) / 2
    left = ANCHOR_X.get(pos, 0.5) * CW + offset_x - cx_img * r
    if pos == 'center' and D >= CW:
        left = min(0, max(CW - D, left))
    if face:
        left = max(M - face[0] * r, min(CW - M - (face[0] + face[2]) * r, left))
    face_c = [left + face[0] * r, top + face[1] * r, face[2] * r, face[3] * r] if face else None
    if not face:
        warnings.append('没检测到人脸：人脸保护检查失效，必须目测确认字和标签没挡脸')

    gap_l, gap_r, gap_b = left > 2, left + D < CW - 2, top + dispH < CH - 2
    if gap_b:
        warnings.append('底图下缘没铺满画面：把 scale 调大，或换一张人物在画面里更靠上的图')
    if (gap_l or gap_r) and pos == 'center':
        warnings.append('底图左右没铺满：scale 调大一点')
    side_gap = max(left, CW - (left + D), 0)
    if side_gap > 120:
        warnings.append(f'底图左右挪了 {side_gap:.0f}px，露出一条模糊边：这张图不适合当前 position，换图或改 center')

    masks = ['linear-gradient(180deg,transparent 0,#000 140px)' if top > 2 else 'linear-gradient(#000,#000)']
    if gap_l or gap_r:
        fl = 'transparent 0,#000 90px' if gap_l else '#000 0'
        fr = '#000 calc(100% - 90px),transparent 100%' if gap_r else '#000 100%'
        masks.append(f'linear-gradient(90deg,{fl},{fr})')

    # ---- 文案规则检查 ----
    lines = spec['main'].split('/')
    n_main = sum(count_chars(l) for l in lines)
    if len(lines) == 1 and count_chars(lines[0]) > 6.5:
        warnings.append(f'主标题一行 {count_chars(lines[0]):g} 字，超过 6 字：建议在语义处用 / 分成两行')
    if len(lines) == 2 and n_main <= 6:
        warnings.append('主标题只有 6 字以内：建议放一行更醒目')
    if n_main > 12:
        warnings.append(f'主标题 {n_main:g} 字，超过 12 字：建议精简字数以保证小图清晰')
    if len(lines) > 2:
        warnings.append('主标题超过两行，请注意是否遮挡面部')

    tags = spec.get('tags', [])[:2]
    if len(spec.get('tags', [])) > 2:
        warnings.append('标签最多 2 个，多余的已忽略')

    # ---- 图层与样式 CSS 组装 ----
    shade_layers = [x for x in (style['shade'].get('top'), style['shade'].get('bottom')) if x and x != 'none']
    shade_bg = ','.join(shade_layers) if shade_layers else 'none'

    ol = p_cfg.get('outline', {})
    ol_color = ol.get('color', '#FFFFFF')
    ol_width = ol.get('width', 7)
    ol_glow = ol.get('glow')
    if ol_glow:
        blur_std = ol.get('glowBlur', 34)
        shadow_dy = 0
        shadow_color = ol_glow
        shadow_opacity = ol.get('glowOpacity', 0.9)
    else:
        blur_std = ol.get('shadowBlur', 14)
        shadow_dy = ol.get('shadowOffsetY', 10)
        shadow_color = '#000'
        shadow_opacity = ol.get('shadowOpacity', 0.40)

    sub_extra_css = ''
    if s_cfg.get('pillBg'):
        pill_c = s_cfg.get('pillColor') or s_cfg['color']
        pill_r = s_cfg.get('pillRadius', 999)
        pill_p = s_cfg.get('pillPadding', '.18em .52em .22em')
        pill_b = f'border:{s_cfg["pillBorder"]};' if s_cfg.get('pillBorder') else ''
        sub_extra_css = (
            f'.sub span{{background:{s_cfg["pillBg"]};color:{pill_c};border-radius:{pill_r}px;'
            f'padding:{pill_p};{pill_b}-webkit-text-stroke:0;text-shadow:none;'
            f'box-shadow:0 10px 28px rgba(0,0,0,.38)}}'
        )

    main_italic_css = 'font-style:italic;' if m_cfg.get('italic') else ''

    # 提亮滤镜
    br = spec.get('brighten')
    photo_filter_css = ''
    cut_filter_val = 'url(#ol)' if ol_width and ol_width > 0 else 'none'
    nofx_filter_val = 'none'
    if br:
        fl = f'brightness({float(br):.3f}) contrast(1.04) saturate(1.06)'
        photo_filter_css = f'filter:{fl};'
        cut_filter_val = f'{fl} {cut_filter_val}' if cut_filter_val != 'none' else fl
        nofx_filter_val = fl

    enable_cutout = bool(p_cfg.get('enableCutout', True)) and bool(spec.get('cutout'))
    text_behind_head = bool(p_cfg.get('textBehindHead', True)) and enable_cutout

    js_cfg = {
        'W': CW,
        'H': CH,
        'M': M,
        'headTop': head_top,
        'headTopY': head_top * CH,
        'scale': scale,
        'position': pos,
        'offsetX': offset_x,
        'mainMax1': m_cfg['maxSize1'],
        'mainMax2': m_cfg['maxSize2'],
        'mainMin': m_cfg['minSize'],
        'lineGapEm': m_cfg['lineGapEm'],
        'mainTop2': m_cfg['top2'],
        'align': m_cfg['align'],
        'keywordColor': m_cfg.get('keywordColor', '#FFFFFF'),
        'subMax': s_cfg['maxSize'],
        'subMin': s_cfg['minSize'],
        'tagSize': t_cfg['size'],
        'shiftR': spec.get('shiftR', 0),
        'face': face_c,
        'top': top,
        'left': left,
        'r': r,
        'grid': ana.get('grid'),
        'tags': tags,
        'effect': spec.get('effect'),
        'defaultEffectColor': style['effect'].get('color', '#FF3B30'),
        'hasSub': bool(spec.get('sub')),
        'textBehindHead': text_behind_head,
        'debug': spec.get('debug', False),
    }

    tags_html = ''.join(
        f'<div class="tag {H.escape(t.get("style", "pill-dark"))}">'
        f'{H.escape(t["text"]).replace("/", "<br>")}</div>'
        for t in tags
    )

    photo = uri(P(spec['image']))
    cut = uri(P(spec['cutout'])) if enable_cutout else ''

    # 决定人物抠图层放在标题之上还是之下
    cut_block = f'<div class="p" id="cutLayer"><img class="cut" id="cut" src="{cut}"></div>' if enable_cutout else ''
    title_block = (
        f'<div class="t main" id="main">{main_html(spec["main"])}</div>\n'
        f'<div class="t sub" id="sub"><span>{H.escape(spec.get("sub", ""))}</span></div>\n'
        f'<svg class="fx" id="fxUnder" viewBox="0 0 {CW} {CH}"></svg>'
    )
    if text_behind_head:
        mid_layers = f'{title_block}\n{cut_block}'
    else:
        mid_layers = f'{cut_block}\n{title_block}'

    doc = TEMPLATE.format(
        CW=CW,
        CH=CH,
        font_main=resolve_font(m_cfg.get('font'), base, 'YSBTH.ttf'),
        font_sub=resolve_font(s_cfg.get('font'), base, 'PMZD.ttf'),
        font_tag=resolve_font(t_cfg.get('font'), base, 'PMZD.ttf'),
        photo=photo,
        left=f'{left:.1f}',
        top=f'{top:.1f}',
        D=f'{D:.1f}',
        dispH=f'{dispH:.1f}',
        masks=','.join(masks),
        photo_filter=photo_filter_css,
        shade_bg=shade_bg,
        cut_filter=cut_filter_val,
        nofx_filter=nofx_filter_val,
        main_color=m_cfg['color'],
        main_stroke_w=m_cfg['strokeWidthEm'],
        main_stroke_c=m_cfg['strokeColor'],
        main_shadow=m_cfg['shadow'],
        main_ls=m_cfg.get('letterSpacing', '.01em'),
        main_italic=main_italic_css,
        sub_bottom=s_cfg.get('bottom', 52),
        sub_align=s_cfg.get('align', 'center'),
        sub_color=s_cfg['color'],
        sub_stroke_w=s_cfg['strokeWidthEm'],
        sub_stroke_c=s_cfg['strokeColor'],
        sub_shadow=s_cfg['shadow'],
        sub_ls=s_cfg.get('letterSpacing', '.02em'),
        sub_extra_css=sub_extra_css,
        tag_dark_bg=t_cfg['darkBg'],
        tag_dark_c=t_cfg['darkColor'],
        tag_acc_bg=t_cfg['accentBg'],
        tag_acc_c=t_cfg['accentColor'],
        tag_acc_border=t_cfg['accentBorder'],
        ol_width=ol_width,
        ol_color=ol_color,
        blur_std=blur_std,
        shadow_dy=shadow_dy,
        shadow_color=shadow_color,
        shadow_opacity=shadow_opacity,
        mid_layers=mid_layers,
        tags=tags_html,
        cfg=json.dumps(js_cfg, ensure_ascii=False).replace('</', '<\\/'),
        js=LAYOUT_JS,
    )

    # 整手外轮廓描边（macOS swift 可用时）
    hc = spec.get('handClose')
    if enable_cutout and hc and hc.get('boxes'):
        if sys.platform == 'darwin' and shutil.which('swift'):
            hand_png = stem + '_hand.png'
            subprocess.run(
                [
                    'swift', '-suppress-warnings',
                    os.path.join(HERE, 'handclose.swift'),
                    P(spec['cutout']), hand_png, str(hc.get('radius', 60)),
                ] + [','.join(str(v) for v in b) for b in hc['boxes']],
                capture_output=True,
            )
            if os.path.exists(hand_png):
                old = f'<div class="p" id="cutLayer"><img class="cut" id="cut" src="{cut}"></div>'
                new = (
                    f'<div class="p" id="cutWrap">'
                    f'<img class="cut" id="cutHand" src="{uri(hand_png)}">'
                    f'<img class="cut nofx" id="cut" src="{cut}"></div>'
                )
                doc = doc.replace(old, new, 1)
            else:
                warnings.append('handClose 没生成整手轮廓图，手仍按手指描边')
        else:
            warnings.append('当前系统不支持 swift handClose，已回退为默认轮廓描边')

    html_path = stem + '.html'
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(doc)

    dom = dump_dom(html_path, CW, CH)
    m = re.search(r'<script id="report" type="application/json">(.*?)</script>', dom, re.S)
    rep = json.loads(m.group(1)) if m and m.group(1).strip() else {'warnings': ['没拿到排版报告（页面脚本可能出错）']}
    rep['warnings'] = warnings + rep.get('warnings', [])
    screenshot(html_path, out_png, CW, CH, dpr=DPR)
    thumb = stem + '_小图.png'
    make_thumb(html_path, out_png, thumb, CW, CH)
    rep.update({
        'style': style.get('name', 'custom'),
        'png': out_png,
        'thumb': thumb,
        'html': html_path,
        'person': {
            'top': round(top),
            'left': round(left),
            'scale': scale,
            'face': [round(v) for v in face_c] if face_c else None,
        },
    })
    with open(stem + '_报告.json', 'w', encoding='utf-8') as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))


TEMPLATE = '''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:"Main";src:url("{font_main}")}}
@font-face{{font-family:"Sub";src:url("{font_sub}")}}
@font-face{{font-family:"Tag";src:url("{font_tag}")}}
html,body{{margin:0;background:#000}}
.c{{position:relative;width:{CW}px;height:{CH}px;overflow:hidden}}
.bgb{{position:absolute;inset:0;background:url("{photo}") center/cover;filter:blur(36px);transform:scale(1.25)}}
.p{{position:absolute;left:{left}px;top:{top}px;width:{D}px;height:{dispH}px}}
.p img{{position:absolute;left:0;top:0;width:100%;height:100%}}
.photo{{{photo_filter}-webkit-mask-image:{masks};-webkit-mask-composite:source-in;mask-composite:intersect}}
.shade{{position:absolute;inset:0;background:{shade_bg}}}
.cut{{filter:{cut_filter}}}
.cut.nofx{{filter:{nofx_filter}}}
.t{{position:absolute;left:0;right:0;line-height:1;white-space:nowrap}}
.t span{{display:inline-block}}
.main{{font-family:"Main","PingFang SC",sans-serif;color:{main_color};letter-spacing:{main_ls};{main_italic}
  -webkit-text-stroke:{main_stroke_w}em {main_stroke_c};paint-order:stroke fill;text-shadow:{main_shadow}}}
.main .ln{{display:block}}
.main .kw{{display:inline}}
.sub{{bottom:{sub_bottom}px;text-align:{sub_align};font-family:"Sub","PingFang SC",sans-serif;color:{sub_color};
  letter-spacing:{sub_ls};-webkit-text-stroke:{sub_stroke_w}em {sub_stroke_c};paint-order:stroke fill;text-shadow:{sub_shadow}}}
{sub_extra_css}
.tag{{position:absolute;font-family:"Tag","PingFang SC",sans-serif;white-space:nowrap;line-height:1;transform-origin:50% 50%}}
.tag.pill-dark{{background:{tag_dark_bg};color:{tag_dark_c};border-radius:999px;padding:.3em .66em .34em;box-shadow:0 8px 22px rgba(0,0,0,.45)}}
.tag.pill-yellow{{background:{tag_acc_bg};color:{tag_acc_c};border-radius:999px;padding:.26em .6em .3em;border:5px solid {tag_acc_border};box-shadow:0 7px 0 {tag_acc_border}}}
.tag.sticker{{background:{tag_acc_bg};color:{tag_acc_c};border-radius:.42em;padding:.2em .52em .26em;border:7px solid #fff;box-shadow:0 0 0 3px {tag_acc_border},9px 11px 0 3px {tag_acc_border}}}
.tag.sticker-dark{{background:{tag_dark_bg};color:{tag_dark_c};border-radius:.42em;padding:.2em .52em .26em;border:7px solid #fff;box-shadow:0 0 0 3px {tag_dark_bg},9px 11px 0 3px rgba(0,0,0,.4)}}
.tag.stamp{{background:{tag_acc_bg};color:{tag_acc_c};border-radius:50%;width:2.9em;height:2.9em;display:flex;align-items:center;justify-content:center;text-align:center;line-height:1.08;padding:0;
  box-shadow:inset 0 0 0 6px {tag_acc_bg},inset 0 0 0 10px {tag_acc_border},0 0 0 7px #fff,0 0 0 10px {tag_acc_border},9px 11px 0 10px rgba(0,0,0,.35)}}
.tag.bubble{{background:#fff;color:{tag_acc_c};border:7px solid {tag_acc_border};border-radius:.9em;padding:.2em .5em .26em;box-shadow:8px 10px 0 rgba(0,0,0,.35)}}
.tag.bubble::after{{content:"";position:absolute;right:.7em;bottom:-.42em;width:.5em;height:.5em;background:#fff;border-right:7px solid {tag_acc_border};border-bottom:7px solid {tag_acc_border};transform:rotate(45deg) skew(12deg,12deg)}}
.tag.tape{{background:#fff;color:#17130d;padding:.26em .55em .3em;border-radius:6px;box-shadow:0 8px 22px rgba(0,0,0,.4)}}
.fx{{position:absolute;left:0;top:0;width:{CW}px;height:{CH}px;overflow:visible;filter:drop-shadow(0 4px 6px rgba(0,0,0,.45))}}
.fx path{{fill:none;stroke-linecap:round;stroke-linejoin:round}}
</style></head><body>
<svg width="0" height="0" style="position:absolute"><filter id="ol" x="-10%" y="-10%" width="120%" height="120%">
<feMorphology in="SourceAlpha" operator="dilate" radius="{ol_width}" result="d"/><feFlood flood-color="{ol_color}"/><feComposite in2="d" operator="in" result="o"/>
<feGaussianBlur in="d" stdDeviation="{blur_std}" result="b"/><feOffset in="b" dy="{shadow_dy}" result="bo"/><feFlood flood-color="{shadow_color}" flood-opacity="{shadow_opacity}"/><feComposite in2="bo" operator="in" result="s"/>
<feMerge><feMergeNode in="s"/><feMergeNode in="o"/><feMergeNode in="SourceGraphic"/></feMerge></filter></svg>
<div class="c">
<div class="bgb"></div>
<div class="p"><img class="photo" src="{photo}"></div>
<div class="shade"></div>
{mid_layers}
<div id="tags">{tags}</div>
<svg class="fx" id="fxTop" viewBox="0 0 {CW} {CH}"></svg>
</div>
<script id="cfg" type="application/json">{cfg}</script>
<script id="report" type="application/json"></script>
<script>{js}</script>
</body></html>'''

LAYOUT_JS = r'''
const C = JSON.parse(document.getElementById('cfg').textContent);
const W = C.W, H = C.H, M = C.M, R = {warnings: []};
const rectOf = el => { const b = el.getBoundingClientRect(); return [b.left, b.top, b.width, b.height]; };
const inter = (a, b, pad = 0) => { if (!a || !b) return 0;
  const x = Math.max(a[0] - pad, b[0]), y = Math.max(a[1] - pad, b[1]);
  const x2 = Math.min(a[0] + a[2] + pad, b[0] + b[2]), y2 = Math.min(a[1] + a[3] + pad, b[1] + b[3]);
  return x2 > x && y2 > y ? (x2 - x) * (y2 - y) : 0; };
const face = C.face;
let fadeStart = H;
function occluded(rc) {
  if (!C.textBehindHead) return 0;
  const g = C.grid; if (!g) return 0; let tot = 0, hit = 0;
  for (let y = rc[1]; y < rc[1] + rc[3]; y += 4) for (let x = rc[0]; x < rc[0] + rc[2]; x += 4) {
    tot++; if (y >= fadeStart) continue;
    const ix = Math.floor((x - C.left) / C.r / g.cell), iy = Math.floor((y - C.top) / C.r / g.cell);
    if (iy >= 0 && iy < g.rows.length && ix >= 0 && ix < g.rows[iy].length && g.rows[iy][ix] === '1') hit++; }
  return tot ? hit / tot : 0; }

function layout() {
  const sub = document.getElementById('sub'), subSpan = sub.querySelector('span');
  let subRect = null;
  if (C.hasSub) {
    let ss = C.subMax; sub.style.fontSize = ss + 'px';
    while (subSpan.getBoundingClientRect().width > W - 2 * M && ss > 52) { ss -= 2; sub.style.fontSize = ss + 'px'; }
    if (ss < C.subMin) R.warnings.push(`副标题太长：字号缩到了 ${ss}px，建议删字`);
    R.subSize = ss; subRect = rectOf(subSpan);
    if (C.textBehindHead) {
      let fadeEnd = subRect[1] - 70; fadeStart = fadeEnd - 120;
      const chin = face ? face[1] + face[3] : 0;
      if (chin > fadeStart) { fadeStart = chin + 6; fadeEnd = Math.max(fadeStart + 50, Math.min(subRect[1] - 12, fadeStart + 120)); }
      const maskTarget = document.getElementById('cutWrap') || document.getElementById('cut');
      if (maskTarget) maskTarget.style.webkitMaskImage =
        `linear-gradient(180deg,#000 0,#000 ${fadeStart - C.top}px,transparent ${fadeEnd - C.top}px)`;
    }
    if (face && (face[1] + face[3]) > subRect[1] - 20) R.warnings.push('副标题会压到下巴：减小 scale，或换一张脸更靠上的图');
  }

  const main = document.getElementById('main');
  const lines = [...main.querySelectorAll('.ln')], spans = lines.map(l => l.querySelector('span'));
  const n = lines.length, maxS = n === 1 ? C.mainMax1 : C.mainMax2;
  const setS = s => {
    main.style.fontSize = s + 'px';
    lines.forEach((l, i) => {
      const a = n === 1 ? (Array.isArray(C.align) && C.align.length === 1 ? C.align[0] : 'C') : (C.align[i] || 'C');
      l.style.marginTop = i ? C.lineGapEm + 'em' : '0';
      l.style.textAlign = a === 'L' ? 'left' : a === 'R' ? 'right' : 'center';
      l.style.paddingLeft = a === 'L' ? M + 'px' : '0';
      l.style.paddingRight = a === 'R' ? Math.max(0, M - (C.shiftR || 0)) + 'px' : '0';
      l.style.transform = a === 'R' ? `translateX(${Math.max(0, (C.shiftR || 0) - M)}px)` : 'none';
    });
    main.style.top = (n === 1 ? Math.max(6, (C.headTopY - 24 - s) / 2) : C.mainTop2) + 'px';
  };
  let s = maxS; setS(s);
  while (Math.max(...spans.map(x => x.getBoundingClientRect().width)) > W - 2 * M && s > 60) { s -= 2; setS(s); }
  const hitsFace = () => face && spans.some(x => inter(rectOf(x), face, 10) > 0);
  while (hitsFace() && s > C.mainMin) { s -= 4; setS(s); }
  if (hitsFace()) R.warnings.push('主标题仍和人脸重叠（字会被脸挡住）：换人物位置、调大 headTop 或缩短文案');
  R.mainSize = s;

  const charOcc = (span) => { const out = []; const tw = document.createTreeWalker(span, NodeFilter.SHOW_TEXT);
    for (let node; (node = tw.nextNode());) { const kw = !!node.parentElement.closest('.kw');
      for (let k = 0; k < node.length; k++) { const ch = node.data[k]; if (!ch.trim()) continue;
        const rg = document.createRange(); rg.setStart(node, k); rg.setEnd(node, k + 1);
        const b = rg.getBoundingClientRect(); out.push({ch, kw, occ: +occluded([b.left, b.top, b.width, b.height]).toFixed(2)}); } }
    return out; };
  R.mainLines = spans.map(x => { const chars = charOcc(x);
    return {text: x.textContent, rect: rectOf(x).map(Math.round), occluded: +occluded(rectOf(x)).toFixed(2),
            maxChar: chars.reduce((m, c) => c.occ > m.occ ? c : m, {ch: '', occ: 0}), chars}; });
  R.mainLines.forEach((l) => l.chars.forEach(c => {
    if (c.occ > 0.45) R.warnings.push(`主标题「${c.ch}」有 ${Math.round(c.occ * 100)}% 被人物挡住，快认不出了`);
    else if (c.kw && c.occ > 0.25) R.warnings.push(`关键词里的「${c.ch}」有 ${Math.round(c.occ * 100)}% 被挡住：建议换关键词或调整 shiftR`); }));
  const textRects = spans.map(rectOf).concat(subRect ? [subRect] : []);

  const anchors = {'left-high': [.2, .42], 'left-mid': [.2, .56], 'left-low': [.2, .7],
                   'right-high': [.8, .42], 'right-mid': [.8, .56], 'right-low': [.8, .7]};
  const tagEls = [...document.querySelectorAll('.tag')];
  R.tags = [];
  tagEls.forEach((el, i) => { const t = C.tags[i];
    el.style.fontSize = (t.size || C.tagSize) + 'px';
    el.style.transform = `rotate(${t.rotate ?? (i ? 4 : -4)}deg)`;
    let [cx, cy] = t.at ? t.at : anchors[t.anchor || (i ? 'right-mid' : 'left-mid')].map((v, k) => v * (k ? H : W));
    const place = () => { const w = el.offsetWidth, h = el.offsetHeight;
      cx = Math.min(Math.max(cx, M + w / 2), W - M - w / 2); cy = Math.min(Math.max(cy, M + h / 2), H - M - h / 2);
      el.style.left = (cx - w / 2) + 'px'; el.style.top = (cy - h / 2) + 'px'; };
    place();
    const blocked = () => { const rc = rectOf(el); return inter(rc, face, 14) > 0 || textRects.some(o => inter(rc, o, 8) > 0); };
    if (blocked()) { const ox = cx, oy = cy, cands = [];
      for (let dx = -440; dx <= 440; dx += 20) for (let dy = -360; dy <= 360; dy += 20) cands.push([dx, dy]);
      cands.sort((a, b) => Math.hypot(a[0], a[1] * 1.3) - Math.hypot(b[0], b[1] * 1.3));
      let ok = false;
      for (const [dx, dy] of cands) { cx = ox + dx; cy = oy + dy; place(); if (!blocked()) { ok = true; break; } }
      if (!ok) { cx = ox; cy = oy; place(); } }
    const rc = rectOf(el);
    if (inter(rc, face, 14) > 0) R.warnings.push(`标签「${t.text}」挡到了脸`);
    if (textRects.some(o => inter(rc, o, 6) > 0)) R.warnings.push(`标签「${t.text}」压到了标题`);
    R.tags.push({text: t.text, rect: rc.map(Math.round)}); textRects.push(rc); });

  if (C.debug && face) { const d = document.createElement('div');
    d.style.cssText = `position:absolute;left:${face[0]}px;top:${face[1]}px;width:${face[2]}px;height:${face[3]}px;outline:4px dashed #0f0;z-index:9`;
    document.querySelector('.c').appendChild(d); }

  const fx = C.effect; if (!fx) return;
  const target = t => { if (Array.isArray(t)) return t.length === 2 ? [t[0], t[1], 0, 0] : t;
    if (t === 'kw') { const k = main.querySelector('.kw'); return k ? rectOf(k) : null; }
    let m = /^main(\d)$/.exec(t || ''); if (m) return spans[+m[1] - 1] ? rectOf(spans[+m[1] - 1]) : null;
    if (t === 'sub') return subRect;
    m = /^tag(\d)$/.exec(t || ''); if (m) return tagEls[+m[1] - 1] ? rectOf(tagEls[+m[1] - 1]) : null;
    return null; };
  const color = fx.color || C.defaultEffectColor || '#FF3B30', f = v => v.toFixed(1);
  const draw = (svgId, d, width) => { const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    p.setAttribute('d', d); p.setAttribute('stroke', color); p.setAttribute('stroke-width', width);
    document.getElementById(svgId).appendChild(p); return p; };
  let path = null;
  if (fx.type === 'keyword') {
    const kws = [...main.querySelectorAll('.kw')];
    kws.forEach(k => k.style.color = fx.color || C.keywordColor || '#FFFFFF');
    if (!kws.length) R.warnings.push('keyword 特效需要在主标题里用 [[ ]] 标出关键词');
    R.effect = {type: 'keyword', words: kws.map(k => k.textContent), rects: kws.map(k => rectOf(k).map(Math.round))};
    return; }
  if (fx.type === 'underline') { const r = target(fx.target || 'kw'); if (!r) { R.warnings.push('underline 找不到目标'); return; }
    const y = r[1] + r[3] + 4, a = r[0] + r[2] * .03, b = r[0] + r[2] * .99;
    path = draw('fxUnder', `M${f(a)} ${f(y + 6)} Q${f((a + b) / 2)} ${f(y - 8)} ${f(b)} ${f(y - 1)}`, fx.width || 14); }
  if (fx.type === 'circle') { const r = target(fx.target || 'kw'); if (!r) { R.warnings.push('circle 找不到目标'); return; }
    const cx = r[0] + r[2] / 2, cy = r[1] + r[3] / 2, rx = r[2] / 2 + 26, ry = r[3] / 2 + 20, pts = [];
    for (let i = 0; i <= 56; i++) { const t = i / 56, a = -2.5 + t * (2 * Math.PI + .55), k = 1 + .03 * Math.sin(3 * a + 1) + t * .07;
      pts.push(f(cx + rx * k * Math.cos(a)) + ' ' + f(cy + ry * k * Math.sin(a))); }
    path = draw('fxTop', 'M' + pts.join(' L'), fx.width || 9); }
  if (fx.type === 'arrow') { const A = target(fx.from), B = target(fx.to);
    if (!A || !B) { R.warnings.push('arrow 需要 from 和 to'); return; }
    const ac = [A[0] + A[2] / 2, A[1] + A[3] / 2], bc = [B[0] + B[2] / 2, B[1] + B[3] / 2];
    const dx = bc[0] - ac[0], dy = bc[1] - ac[1], L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L;
    const edge = (r, u, v) => (r[2] || r[3]) ? Math.min(r[2] / 2 / Math.max(Math.abs(u), 1e-3), r[3] / 2 / Math.max(Math.abs(v), 1e-3)) + 16 : 0;
    const s0 = [ac[0] + ux * edge(A, ux, uy), ac[1] + uy * edge(A, ux, uy)], e = [bc[0] - ux * edge(B, ux, uy), bc[1] - uy * edge(B, ux, uy)];
    const len = Math.hypot(e[0] - s0[0], e[1] - s0[1]), bend = len * .18 * (fx.bend ?? 1);
    const c = [(s0[0] + e[0]) / 2 - uy * bend, (s0[1] + e[1]) / 2 + ux * bend];
    const tx = e[0] - c[0], ty = e[1] - c[1], tl = Math.hypot(tx, ty), hx = tx / tl, hy = ty / tl, hl = 36;
    const head = ang => [e[0] - hl * (hx * Math.cos(ang) - hy * Math.sin(ang)), e[1] - hl * (hy * Math.cos(ang) + hx * Math.sin(ang))];
    const h1 = head(.5), h2 = head(-.5);
    path = draw('fxTop', `M${f(s0[0])} ${f(s0[1])} Q${f(c[0])} ${f(c[1])} ${f(e[0])} ${f(e[1])} M${f(h1[0])} ${f(h1[1])} L${f(e[0])} ${f(e[1])} L${f(h2[0])} ${f(h2[1])}`, fx.width || 10); }
  if (path) { const b = path.getBBox(), rc = [b.x, b.y, b.width, b.height];
    R.effect = {type: fx.type, rect: rc.map(Math.round)};
    if (fx.type !== 'underline' && inter(rc, face, 6) > 0) R.warnings.push(`特效 ${fx.type} 碰到了脸的范围，目测确认`); }
}
Promise.all([document.fonts.load('100px Main'), document.fonts.load('100px Sub'), document.fonts.load('100px Tag')]).then(() => {
  try { layout(); } catch (e) { R.warnings.push('排版脚本出错：' + e.message); }
  document.getElementById('report').textContent = JSON.stringify(R);
});
'''

if __name__ == '__main__':
    main()
