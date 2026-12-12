# -*- coding: utf-8 -*-
"""Fig 1：可及性判据（2×2，17 cm 宽，300 dpi）
a 写-擦稳态示意 | b A_F vs f0 的曲线族（含 rho=0 退化解）
c 临界 f0* vs rho（三条 theta） | d (f0, That) 相图：两口径三区

样式与 Fig 2/3 一致。
"""
import csv, math, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))

def _p(name):
    """在多个可能位置查找输入文件：同目录 → ../data/ → ../"""
    for cand in (os.path.join(HERE, name),
                 os.path.join(HERE, '..', 'data', name),
                 os.path.join(HERE, '..', name)):
        if os.path.exists(cand):
            return os.path.normpath(cand)
    return os.path.join(HERE, name)

DPI = 300
CM = DPI / 2.54
W = int(17.0 * CM)
H = int(12.0 * CM)

_FONT_CANDIDATES = (
    (r'C:\Windows\Fonts\segoeui.ttf', r'C:\Windows\Fonts\segoeuib.ttf'),
    ('/System/Library/Fonts/Supplemental/Arial.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'),
    ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
)


def _font_pair():
    for reg, bold in _FONT_CANDIDATES:
        if os.path.exists(reg) and os.path.exists(bold):
            return reg, bold
    return None, None

FONT, FONTB = _font_pair()
INK = (32, 38, 48)
MUTE = (120, 130, 142)
RULE = (228, 232, 238)
BLUE = (46, 106, 168)
BLUE_L = (150, 182, 214)
RED = (184, 50, 50)
AMBER = (168, 116, 38)
PALE_B = (232, 238, 246)
PALE_O = (248, 238, 226)


GAMMA, THETA, RHO, ETA2, THAT, F0 = '\u03b3', '\u03b8', '\u03c1', '\u03b7\u00b2', 'T\u0302', 'f\u2080'
TIMES, MINUS, ARROW, GEQ = '\u00d7', '\u2212', '\u2192', '\u2265'


def f(pt, bold=False):
    p = FONTB if bold else FONT
    if p is None:
        return ImageFont.load_default()
    return ImageFont.truetype(p, int(round(pt * DPI / 72)))



def _draw_hat(dr, bb, fill, lw):
    """在文字 bbox 正上方居中画帽。

    Pillow 无 raqm 时，组合符 U+0302 按零前进宽度画在基字右缘之外（外观=浮帽），
    故不直接写 'T\\u0302'，改为自绘两段线段，位置由 bbox 决定。
    """
    cx = (bb[0] + bb[2]) / 2.0
    w = max(4.0, float(bb[2] - bb[0]))
    hw = w * 0.30
    hh = hw * 0.95
    top = bb[1] - hh - max(1.0, w * 0.05)
    dr.line([(cx - hw, top + hh), (cx, top)], fill=fill, width=lw)
    dr.line([(cx, top), (cx + hw, top + hh)], fill=fill, width=lw)


def hat_text(d, x, y, pt, fill, bold=False):
    """画 T 并在其正上方居中加自绘帽；返回宽度。"""
    ft = f(pt, bold)
    xi, yi = int(round(x)), int(round(y))
    bb = d.d.textbbox((xi, yi), 'T', font=ft, anchor='ls')
    if os.environ.get('FIGCHECK') and d.img is not None:
        _TEXTBOXES.append(('T+HAT', bb))
    d.d.text((xi, yi), 'T', font=ft, fill=fill, anchor='ls')
    _draw_hat(d.d, bb, fill, max(1, int(round(pt * DPI / 72 * 0.09))))
    return d.d.textlength('T', font=ft)


def sub_text(d, x, y, base, subs, pt, fill, halo=None, pad=3):
    """y = baseline。画 base 后接小一号下移的 subs，返回总宽。"""
    fb, fs = f(pt), f(pt * 0.70)
    wb = d.d.textlength(base, font=fb)
    ws = d.d.textlength(subs, font=fs)
    total = wb + ws + 0.5
    if os.environ.get('FIGCHECK') and d.img is not None:
        _bb = (x, y - pt * DPI / 72, x + total, y + pt * 0.28 * DPI / 72)
        _r = _probe(d.img, _bb, (base + subs)[:40])
        _TEXTBOXES.append((str(base + subs)[:24], _bb))
        if _r > 0.02:
            _CONFLICTS.append((_r, (base + subs)[:40], _bb))
    if halo is not None:
        d.d.rectangle([int(x - pad), int(y - pt * DPI / 72 - pad),
                       int(x + total + pad), int(y + pt * 0.28 * DPI / 72 + pad)], fill=halo)
    d.d.text((int(round(x)), int(round(y))), base, font=fb, fill=fill, anchor='ls')
    d.d.text((int(round(x + wb + 0.5)), int(round(y + pt * 0.24 * DPI / 72))),
             subs, font=fs, fill=fill, anchor='ls')
    return total


def txt_halo(d, x, y, s_, pt, fill, anchor='ls', halo=(255, 255, 255), pad=3, bold=False):
    """带底衬的文字：先铺背景再写字，曲线/网格线不会穿过文字"""
    xi, yi = int(round(x)), int(round(y))
    ft = f(pt, bold)
    bb = d.d.textbbox((xi, yi), s_, font=ft, anchor=anchor)
    if os.environ.get('FIGCHECK') and d.img is not None:
        _r = _probe(d.img, bb, s_[:40])
        _TEXTBOXES.append((str(s_)[:24], bb))
        if _r > 0.02:
            _CONFLICTS.append((_r, s_[:40], bb))
    d.d.rectangle([bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad], fill=halo)
    d.d.text((xi, yi), s_, font=ft, fill=fill, anchor=anchor)


# ---------- 文字-图形冲突探针（FIGCHECK=1 时启用）----------
_CONFLICTS = []


def _probe(img, bb, label):
    """返回 bbox 内深色像素比例；>0.02 视为文字压在图形上"""
    x0, y0, x1, y1 = [int(round(v)) for v in bb]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(img.width, x1), min(img.height, y1)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    px = img.load()
    dark = tot = 0
    for yy in range(y0, y1, 2):
        for xx in range(x0, x1, 2):
            p = px[xx, yy]
            lum = 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]
            tot += 1
            if lum < 190:
                dark += 1
    return dark / max(1, tot)


_TEXTBOXES = []


def _report():
    """三类检查：文字压图形、文字互相重叠、文字越界"""
    ok = True
    if _CONFLICTS:
        ok = False
        print(f'  FIGCHECK 文字压图形: {len(_CONFLICTS)} 处')
        for ratio, label, bb in sorted(_CONFLICTS, key=lambda t: -t[0]):
            print(f'    {ratio*100:5.1f}%  {label!r}  bbox={tuple(int(v) for v in bb)}')
    # 文字-文字
    ov = []
    for i in range(len(_TEXTBOXES)):
        li, bi = _TEXTBOXES[i]
        for j in range(i + 1, len(_TEXTBOXES)):
            lj, bj = _TEXTBOXES[j]
            ax0, ay0, ax1, ay1 = bi
            bx0, by0, bx1, by1 = bj
            ix = min(ax1, bx1) - max(ax0, bx0)
            iy = min(ay1, by1) - max(ay0, by0)
            if ix > 1 and iy > 1:
                ov.append((min(ix, iy), li, lj))
    if ov:
        ok = False
        print(f'  FIGCHECK 文字互相重叠: {len(ov)} 对')
        for d_, li, lj in sorted(ov, key=lambda t: -t[0])[:12]:
            print(f'    重叠 {d_:.0f}px  {li!r} x {lj!r}')
    if ok:
        print('  FIGCHECK: 通过（无压图形、无文字重叠）')


class IntDraw:
    def __init__(self, d, img=None):
        self.d = d
        self.img = img

    @staticmethod
    def _iw(kw):
        if 'width' in kw and kw['width'] is not None:
            kw = dict(kw)
            kw['width'] = max(1, int(round(kw['width'])))
        return kw

    def line(self, xy, **kw):
        self.d.line([(int(round(x)), int(round(y))) for x, y in xy], **self._iw(kw))

    def rectangle(self, xy, **kw):
        self.d.rectangle([int(round(v)) for v in xy], **self._iw(kw))

    def ellipse(self, xy, **kw):
        self.d.ellipse([int(round(v)) for v in xy], **self._iw(kw))

    def polygon(self, xy, **kw):
        self.d.polygon([(int(round(x)), int(round(y))) for x, y in xy], **self._iw(kw))

    def text(self, xy, *a, **kw):
        if os.environ.get('FIGCHECK') and len(a) >= 1:
            _xi, _yi = int(round(xy[0])), int(round(xy[1]))
            _bb = self.d.textbbox((_xi, _yi), a[0], font=kw.get('font'), anchor=kw.get('anchor', 'la'))
            _r = _probe(self.img, _bb, str(a[0])[:40])
            _TEXTBOXES.append((str(a[0])[:24], _bb))
            if _r > 0.02:
                _CONFLICTS.append((_r, str(a[0])[:40], _bb))
        self.d.text((int(round(xy[0])), int(round(xy[1]))), *a, **kw)


def load():
    out = {}
    with open(_p('fig1_data.csv'), encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            out.setdefault((r['panel'], r['series']), []).append((float(r['x']), float(r['y'])))
    for k in out:
        out[k].sort()
    return out


def axes(d, box, xr, yr, xt, yt, xlab, fs=7.0):
    x0, y0, x1, y1 = [int(round(v)) for v in box]

    def TX(v):
        return x0 + (v - xr[0]) / (xr[1] - xr[0]) * (x1 - x0)

    def TY(v):
        return y1 - (v - yr[0]) / (yr[1] - yr[0]) * (y1 - y0)

    for t in yt:
        yy = TY(t)
        d.line([(x0, yy), (x1, yy)], fill=RULE, width=1)
        d.text((x0 - 10, yy), f'{t:g}', font=f(fs), fill=INK, anchor='rm')
    for t in xt:
        xx = TX(t)
        d.line([(xx, y1), (xx, y1 + 7)], fill=INK, width=1.4)
        d.text((xx, y1 + 20), f'{t:g}', font=f(fs), fill=INK, anchor='ma')
    d.line([(x0, y1), (x1, y1)], fill=INK, width=1.6)
    d.line([(x0, y0), (x0, y1)], fill=INK, width=1.6)
    d.text(((x0 + x1) / 2, y1 + 64), xlab, font=f(fs + 0.3), fill=INK, anchor='ma')
    return x0, y0, x1, y1, TX, TY


def arrow(d, p0, p1, col, w=1.8, head=9):
    x0, y0 = p0
    x1, y1 = p1
    ang = math.atan2(y1 - y0, x1 - x0)
    d.line([(x0, y0), (x1 - head * 0.7 * math.cos(ang), y1 - head * 0.7 * math.sin(ang))],
           fill=col, width=w)
    d.polygon([(x1, y1),
               (x1 - head * math.cos(ang - 0.42), y1 - head * math.sin(ang - 0.42)),
               (x1 - head * math.cos(ang + 0.42), y1 - head * math.sin(ang + 0.42))], fill=col)


def main():
    cv = load()
    img = Image.new('RGB', (W, H), 'white')
    d = IntDraw(ImageDraw.Draw(img), img)

    d.text((int(0.55 * CM), int(0.26 * CM)), 'An accessibility criterion for palmitoylation-gated death',
           font=f(11, True), fill=INK)
    _x0s, _y0s = int(0.55 * CM), int(0.26 * CM) + 94
    _w = sub_text(d, _x0s, _y0s, 'A = ' + F0 + ' \u00b7 R', 'ceil', 7.2, MUTE)
    _w += sub_text(d, _x0s + _w + 3, _y0s, '(' + RHO + ') \u00b7 ', '', 7.2, MUTE)
    _w += hat_text(d, _x0s + _w + 3, _y0s, 7.2, MUTE)
    _w += sub_text(d, _x0s + _w + 3, _y0s, ' / ' + THETA + '     with     R', 'ceil', 7.2, MUTE)
    sub_text(d, _x0s + _w + 3, _y0s,
             ' = (1+r)/(1+' + RHO + 'r),  r = 1/' + F0 + ' ' + MINUS + ' 1', '', 7.2, MUTE)

    L = int(0.55 * CM)
    lab = int(0.95 * CM)
    gap = int(1.45 * CM)
    colw = (W - L - 2 * lab - gap - int(0.40 * CM)) / 2
    top1 = int(1.52 * CM)
    hgt = int(3.35 * CM)
    top2 = int(6.72 * CM)

    def title(x, y, letter, text):
        """面板字母与标题：同一基线（原版字母底低 4px），间距按字母实宽恒定（原版 6–12px 跳动）"""
        fl, ft = f(10.5, True), f(7.8, True)
        base = y + ft.getmetrics()[0]
        d.text((x, base), letter, font=fl, fill=INK, anchor='ls')
        wl = d.d.textlength(letter, font=fl)
        d.text((x + wl + 10, base), text, font=ft, fill=INK, anchor='ls')

    # ================= 1a 机制示意 =================
    px = L + lab
    title(px, top1, 'a', 'write-erase steady state sets the baseline')
    bx0 = px
    by0 = top1 + int(0.72 * CM)
    bx1 = px + colw
    by1 = by0 + hgt

    bw, bh = int(1.98 * CM), int(0.80 * CM)
    ymid = by0 + int(1.02 * CM)
    left = (bx0 + 8, ymid - bh // 2)
    right = (bx1 - bw - 8, ymid - bh // 2)

    for (x, y) in (left, right):
        d.rectangle([x, y, x + bw, y + bh], outline=INK, width=1.5)
    d.text((left[0] + bw / 2, left[1] + 16), 'TECR', font=f(7.0, True), fill=INK, anchor='ma')
    d.text((left[0] + bw / 2, left[1] + 46), 'unpalmitoylated', font=f(5.8), fill=MUTE, anchor='ma')
    d.text((right[0] + bw / 2, right[1] + 16), 'TECR-S-Cys', font=f(7.0, True), fill=INK, anchor='ma')
    d.text((right[0] + bw / 2, right[1] + 46), 'palmitoylated', font=f(5.8), fill=MUTE, anchor='ma')

    xa = left[0] + bw + 10
    xb = right[0] - 10
    ytop = left[1] + 20
    ybot = left[1] + bh - 12
    arrow(d, (xa, ytop), (xb, ytop), BLUE)
    arrow(d, (xb, ybot), (xa, ybot), AMBER)
    d.text(((xa + xb) / 2, ytop - 42), 'write w (ZDHHC5/2)', font=f(6.0), fill=BLUE, anchor='ma')
    # 原 ybot+10 时标签墨迹距方框底仅 6px，下移 8px 使间隙 11px（与 write w 侧对称）
    d.text(((xa + xb) / 2, ybot + 18), 'erase e (ABHD10)', font=f(6.0), fill=AMBER, anchor='ma')

    yy = ymid + bh // 2 + int(0.62 * CM)
    # 全部用 baseline 对齐，行距 34 px（最大字号 7.6 pt = 32 px，留 2 px 余量）
    sub_text(d, bx0 + 4, yy + 20, F0 + ' = w / (w + e)', '', 7.6, INK)
    d.d.text((int(bx0 + 4), int(yy + 64)), 'erase blocked, residual ' + RHO + ':',
             font=f(6.4), fill=MUTE, anchor='ls')
    _wx = bx0 + 4
    _wy = yy + 108
    _w1 = sub_text(d, _wx, _wy, 'f = R', 'ceil', 6.8, INK)
    _ph = '(' + RHO + ') \u00b7 ' + F0 + ',   A = f \u00b7 '
    _wp = sub_text(d, _wx + _w1 + 2, _wy, _ph, '', 6.8, INK)
    _wt = hat_text(d, _wx + _w1 + 2 + _wp, _wy, 6.8, INK)
    sub_text(d, _wx + _w1 + 2 + _wp + _wt, _wy, ' / ' + THETA, '', 6.8, INK)
    d.d.text((int(bx0 + 4), int(yy + 160)), 'death if A ' + GEQ + ' 1',
             font=f(7.4, True), fill=RED, anchor='ls')

    # ================= 1b A_F vs f0 =================
    px += colw + gap + lab
    title(px, top1, 'b', 'both writers and erasers matter')
    box = (px, top1 + int(0.72 * CM), px + colw, top1 + int(0.72 * CM) + hgt)
    x0, y0, x1, y1, TX, TY = axes(d, box, (0, 50), (0, 2.4),
                                  [10, 20, 30, 40], [0, 0.5, 1.0, 1.5, 2.0],
                                  'baseline palmitoylated fraction ' + F0 + ' (%)')

    yy = TY(1.0)
    d.line([(x0 + 3, yy), (x1 - 3, yy)], fill=(158, 166, 178), width=1.1)
    _waf = 0
    _xf = x1 - 8
    _wA = d.d.textlength('A', font=f(6.4))
    _wF = d.d.textlength('F', font=f(6.4 * 0.70))
    _tot = _wA + _wF + 0.5 + d.d.textlength(' = 1', font=f(6.4))
    txt_halo(d, _xf - _tot, yy - 26, '', 6.4, MUTE, anchor='ls')
    sub_text(d, _xf - _tot, yy - 14, 'A', 'F', 6.4, MUTE, halo=(255, 255, 255))
    txt_halo(d, _xf - _tot + _wA + _wF + 3, yy - 14, '= 1', 6.4, MUTE, anchor='ls')

    greys = [BLUE, (120, 150, 184), (158, 178, 200), (186, 198, 212), (206, 214, 224), (224, 228, 234)]
    for rho, col in zip([0.0, 0.05, 0.1, 0.2, 0.3, 0.5], greys):
        pts = [(TX(x * 100), TY(min(y, 2.38))) for x, y in cv[('1b', f'rho{rho:g}')]]
        d.line(pts, fill=col, width=2.2 if rho in (0.0, 0.3) else 1.5)
    txt_halo(d, TX(48), TY(2.0) - 14, RHO + ' = 0', 6.3, BLUE, anchor='rs')
    txt_halo(d, TX(48), TY(1.33) - 14, RHO + ' = 0.5', 6.3, (150, 160, 172), anchor='rs')
    d.text((x0 + 5, y0 + 7), 'curves: ' + RHO + ' = 0, 0.05, 0.1, 0.2, 0.3, 0.5',
           font=f(6.2), fill=MUTE)

    # ================= 1c 临界 f0* =================
    px = L + lab
    title(px, top2, 'c', 'where the switch becomes triggerable')
    box = (px, top2 + int(0.72 * CM), px + colw, top2 + int(0.72 * CM) + hgt)
    x0, y0, x1, y1, TX, TY = axes(d, box, (0, 68), (0, 55),
                                  [10, 20, 30, 40, 50], [0, 10, 20, 30, 40, 50],
                                  'residual turnover after erase block, ' + RHO + ' (%)')

    for th, col, lw in ((0.4, (186, 198, 212), 1.6), (0.5, BLUE, 2.4), (0.6, (120, 140, 168), 1.6)):
        pts = [(TX(x * 100), TY(y * 100)) for x, y in cv[('1c', f'th{th:g}')]]
        d.line(pts, fill=col, width=lw)
    # 三个曲线末端标签原基线分别落在 28.6/37.5/47.4，文字跨越 30/40/50 网格线；
    # 统一抬到各自网格线上方，避免"骑线"（文字高 3.6 单位，故基线取 30.2/40.2/50.0）
    txt_halo(d, TX(57.4), TY(30.2), THETA + ' = 0.4', 6.3, (150, 160, 172), anchor='ls')
    txt_halo(d, TX(57.4), TY(40.2), THETA + ' = 0.5', 6.3, BLUE, anchor='ls')
    txt_halo(d, TX(57.4), TY(50.0), THETA + ' = 0.6', 6.3, (120, 140, 168), anchor='ls')

    # 基准点：theta=0.5, rho=0.3 -> 23.1%
    xx, yy = TX(30), TY(23.1)
    d.line([(xx, y1), (xx, yy)], fill=RED, width=1.0)
    d.line([(x0, yy), (xx, yy)], fill=RED, width=1.0)
    d.ellipse([xx - 4, yy - 4, xx + 4, yy + 4], fill=RED)
    txt_halo(d, xx + 14, yy + 32, '23.1%', 6.8, RED, anchor='ls', bold=True)

    # ================= 1d 相图 =================
    px += colw + gap + lab
    title(px, top2, 'd', 'the two calibers disagree in a band')
    box = (px, top2 + int(0.72 * CM), px + colw, top2 + int(0.72 * CM) + hgt)
    x0, y0, x1, y1, TX, TY = axes(d, box, (5, 45), (0.4, 3.6),
                                  [10, 20, 30, 40], [0.5, 1, 1.5, 2, 2.5, 3, 3.5],
                                  'baseline palmitoylated fraction ' + F0 + ' (%)')

    # 三区底色
    xstar = 23.08
    d.rectangle([TX(5), y0, TX(xstar), y1], fill=PALE_B)
    d.rectangle([TX(xstar), y0, TX(45), y1], fill=PALE_O)

    # 边界 T = 1/A_F
    pts = [(TX(x * 100), TY(min(y, 3.55))) for x, y in cv[('1d', 'That_boundary')] if x <= 0.232]
    d.line(pts, fill=INK, width=2.0)
    d.line([(TX(xstar), y0), (TX(xstar), y1)], fill=RED, width=1.4)

    d.text((TX(15), TY(2.9)), 'amount only', font=f(6.6, True), fill=(70, 96, 130), anchor='ma')
    d.text((TX(15), TY(1.1)), 'neither', font=f(6.6, True), fill=(70, 96, 130), anchor='ma')
    d.text((TX(36), TY(2.9)), 'both', font=f(6.6, True), fill=AMBER, anchor='ma')
    _waf = sub_text(d, TX(xstar) + 10, y0 + 34, 'A', 'F', 6.4, RED, halo=PALE_O)
    txt_halo(d, TX(xstar) + 12 + _waf, y0 + 34, '= 1', 6.4, RED, anchor='ls', halo=PALE_O)

    p = os.path.join(HERE, 'Fig1.png')
    img.save(p, dpi=(DPI, DPI))
    print('saved', p, img.size)
    if os.environ.get('FIGCHECK'):
        _report()


if __name__ == '__main__':
    main()
