# -*- coding: utf-8 -*-
"""Fig 2：四重可识别性障碍诊断图 — v3 极简版

设计原则（针对"内容互相干扰"）：
1. 图内只保留每格的核心数字，其余统计量进图注 —— 期刊常规做法
2. 面板间距加大、标题与框之间留白、框线改浅灰不抢视线
3. 2c 改横向点区间图（原箱线图须线过长把其余三组压扁，是"互相干扰"的主因）
4. 去掉重复标注（2c 的四个倍数标签 + 1.0x 灰线；2d 的重复说明句）

输出：Fig2.png（17 cm 宽，300 dpi）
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
H = int(13.1 * CM)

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

INK = (32, 38, 48)        # 主文字
MUTE = (120, 130, 142)    # 次要文字
RULE = (228, 232, 238)    # 框线/网格（浅）
BLUE = (46, 106, 168)
BLUE_L = (150, 182, 214)
FILL = (232, 240, 248)
RED = (184, 50, 50)


def f(pt, bold=False):
    p = FONTB if bold else FONT
    if p is None:
        return ImageFont.load_default()
    return ImageFont.truetype(p, int(round(pt * DPI / 72)))


# ---------- 文字-图形冲突探针（FIGCHECK=1 时启用）----------
_CONFLICTS = []


def _probe(img, bb, label):
    """返回 bbox 内深色像素比例；>0.02 视为文字压在图形上（浅灰网格线不计）"""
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
    """自动把浮点坐标取整的 ImageDraw 包装，避免 PIL 的 TypeError"""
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

    def text(self, xy, *a, **kw):
        if os.environ.get('FIGCHECK') and len(a) >= 1:
            _xi, _yi = int(round(xy[0])), int(round(xy[1]))
            _bb = self.d.textbbox((_xi, _yi), a[0], font=kw.get('font'), anchor=kw.get('anchor', 'la'))
            _r = _probe(self.img, _bb, str(a[0])[:40])
            _TEXTBOXES.append((str(a[0])[:24], _bb))
            if _r > 0.02:
                _CONFLICTS.append((_r, str(a[0])[:40], _bb))
        self.d.text((int(round(xy[0])), int(round(xy[1]))), *a, **kw)


def betacf(a, b, x, itmax=300, eps=3e-12):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    d = 1e-30 if abs(d) < 1e-30 else 1.0 / d
    h = d
    for m in range(1, itmax + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1e-30 if abs(d) < 1e-30 else 1.0 / d
        c = 1.0 + aa / c
        c = 1e-30 if abs(c) < 1e-30 else c
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1e-30 if abs(d) < 1e-30 else 1.0 / d
        c = 1.0 + aa / c
        c = 1e-30 if abs(c) < 1e-30 else c
        dc = d * c
        h *= dc
        if abs(dc - 1.0) < eps:
            break
    return h


def betai(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lb + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * betacf(a, b, x) / a
    return 1.0 - front * betacf(b, a, 1 - x) / b


def group_stats(g1, g2):
    """返回 (eta2, omega2, F, p, cohen_d, n)"""
    n1, n2 = len(g1), len(g2)
    n = n1 + n2
    m1, m2 = sum(g1) / n1, sum(g2) / n2
    gm = (sum(g1) + sum(g2)) / n
    ssb = n1 * (m1 - gm) ** 2 + n2 * (m2 - gm) ** 2
    ssw = sum((x - m1) ** 2 for x in g1) + sum((x - m2) ** 2 for x in g2)
    sst = ssb + ssw
    eta2 = ssb / sst
    df1, df2 = 1, n - 2
    msw = ssw / df2
    fval = (ssb / df1) / msw
    omega2 = (ssb - df1 * msw) / (sst + msw)
    p = betai(df2 / 2, 0.5, df2 / (df2 + fval))
    d = (m2 - m1) / math.sqrt(msw)
    return eta2, omega2, fval, p, d, n


def load():
    with open(_p('fig2_data.csv'), encoding='utf-8-sig') as fh:
        return [r for r in csv.DictReader(fh)]


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def pearson(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    return sxy / math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))


def sd(v):
    m = sum(v) / len(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


def q(v, p):
    s = sorted(v)
    h = (len(s) - 1) * p
    lo = int(math.floor(h))
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (h - lo) * (s[hi] - s[lo])


def axes(d, box, xr, yr, xt, yt, xlab=None, fs=7.5, xfmt='{:g}'):
    box = tuple(int(v) for v in box)
    """浅灰框 + 刻度 + 网格；越界刻度自动跳过"""
    x0, y0, x1, y1 = box
    for t in yt:
        if not (yr[0] <= t <= yr[1]):
            continue
        yy = y1 - (t - yr[0]) / (yr[1] - yr[0]) * (y1 - y0)
        d.line([(x0, yy), (x1, yy)], fill=RULE, width=1)
        d.text((x0 - 12, yy), xfmt.format(t), font=f(fs), fill=INK, anchor='rm')
    for t in xt:
        if not (xr[0] <= t <= xr[1]):
            continue
        xx = x0 + (t - xr[0]) / (xr[1] - xr[0]) * (x1 - x0)
        d.line([(xx, y1), (xx, y1 + 8)], fill=INK, width=1.6)
        d.text((xx, y1 + 20), xfmt.format(t), font=f(fs), fill=INK, anchor='ma')
    d.line([(x0, y1), (x1, y1)], fill=INK, width=1.6)
    d.line([(x0, y0), (x0, y1)], fill=INK, width=1.6)
    if xlab:
        d.text(((x0 + x1) / 2, y1 + 64), xlab, font=f(fs + 0.3), fill=INK, anchor='ma')
    return x0, y0, x1, y1


def main():
    rows = load()
    prot = [fl(r['TECR']) for r in rows]
    prot = [x for x in prot if x is not None]

    img = Image.new('RGB', (W, H), 'white')
    d = IntDraw(ImageDraw.Draw(img), img)

    L, Rr = int(1.55 * CM), W - int(0.55 * CM)     # 左右可用区
    gutter = int(2.35 * CM)                          # 栏间距（加大）
    colw = (Rr - L - gutter) / 2

    d.text((int(0.55 * CM), int(0.28 * CM)), 'Four identifiability barriers', font=f(11.5, True), fill=INK)
    d.text((int(0.55 * CM), int(0.28 * CM) + 66),
           'CPTAC-2 colorectal cancer (coad_cptac_2019)  ·  protein and mRNA values as distributed',
           font=f(7), fill=MUTE)

    # 行几何：标题 / 框
    row_top = [int(1.45 * CM), int(7.55 * CM)]
    hgt = int(3.70 * CM)

    def title(x, y, letter, text):
        """面板字母与标题：同一基线（原版按 ascender 对齐再 +3 致基线不齐）、间距按字母实宽恒定"""
        fl, ft = f(11, True), f(8.5, True)
        base = y + ft.getmetrics()[0]
        d.text((x, base), letter, font=fl, fill=INK, anchor='ls')
        wl = d.d.textlength(letter, font=fl)
        d.text((x + wl + 10, base), text, font=ft, fill=INK, anchor='ls')

    # ================= 2a =================
    px, py = L, row_top[0]
    title(px + int(0.95 * CM), py, 'a', 'mRNA is not a proxy for protein')
    pairs = [(fl(r['TECR_mrna']), fl(r['TECR'])) for r in rows]
    pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
    xs = [a for a, _ in pairs]
    ys = [b for _, b in pairs]
    rp = pearson(xs, ys)

    box = (px + int(0.95 * CM), py + int(0.55 * CM), px + colw, py + int(0.55 * CM) + hgt)
    xr = (math.floor(min(xs)) - 0.2, math.ceil(max(xs)) + 0.2)
    yr = (math.floor(min(ys) * 2) / 2 - 0.25, math.ceil(max(ys) * 2) / 2 + 0.55)
    X0, Y0, X1, Y1 = axes(d, box, xr, yr, [8, 9, 10, 11, 12], [-1, -0.5, 0, 0.5, 1],
                          'TECR mRNA (log\u2082)')

    def PX(v): return int(X0 + (v - xr[0]) / (xr[1] - xr[0]) * (X1 - X0))
    def PY(v): return int(Y1 - (v - yr[0]) / (yr[1] - yr[0]) * (Y1 - Y0))

    for a, b in pairs:
        d.ellipse([PX(a) - 3.6, PY(b) - 3.6, PX(a) + 3.6, PY(b) + 3.6], fill=BLUE_L)
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sl = sum((a - mx) * (b - my) for a, b in pairs) / sum((a - mx) ** 2 for a in xs)
    ic = my - sl * mx
    d.line([(PX(xr[0]), PY(ic + sl * xr[0])), (PX(xr[1]), PY(ic + sl * xr[1]))], fill=RED, width=2.4)
    d.text((X1 - 10, Y0 + 10), f'r = {rp:.3f}   n = {len(pairs)}', font=f(8.5, True),
           fill=RED, anchor='ra')

    # ================= 2b =================
    px = L + colw + gutter
    title(px + int(0.95 * CM), row_top[0], 'b', 'protein varies little across tumours')
    box = (px + int(0.95 * CM), row_top[0] + int(0.55 * CM), px + colw, row_top[0] + int(0.55 * CM) + hgt)
    lo, hi = math.floor(min(prot) * 4) / 4, math.ceil(max(prot) * 4) / 4
    nb = 16
    cnt = [0] * nb
    for v in prot:
        cnt[min(nb - 1, int((v - lo) / (hi - lo) * nb))] += 1
    ymax = math.ceil(max(cnt) * 1.26 / 5) * 5
    X0, Y0, X1, Y1 = axes(d, box, (lo, hi), (0, ymax), [-1, -0.5, 0, 0.5, 1],
                          [v for v in range(0, int(ymax) + 1, 5)],
                          'TECR protein (log₂)')
    bw = (X1 - X0) / nb
    for i, c in enumerate(cnt):
        bx = X0 + i * bw
        bh = (c / ymax) * (Y1 - Y0)
        d.rectangle([bx + 1.5, Y1 - bh, bx + bw - 1.5, Y1], fill=BLUE_L, outline=BLUE, width=1)
    d.text((X1 - 10, Y0 + 10), f'SD = {sd(prot):.3f} log₂', font=f(8.5, True), fill=INK, anchor='ra')

    # ================= 2c：横向点区间图 =================
    px = L
    py = row_top[1]
    title(px + int(0.95 * CM), py, 'c', 'control proteins sit at the same median')
    genes = ['TECR', 'CEACAM5', 'TGFBI', 'GAPDH']
    stats = {}
    for g in genes:
        v = [fl(r[g]) for r in rows]
        v = [x for x in v if x is not None]
        stats[g] = (2 ** q(v, 0.5), 2 ** q(v, 0.25), 2 ** q(v, 0.75), 2 ** min(v), 2 ** max(v))

    box = (px + int(0.95 * CM), py + int(0.55 * CM), px + colw, py + int(0.55 * CM) + hgt)
    X0, Y0, X1, Y1 = box
    xlo, xhi = 0.12, 9.2

    def LX(v): return int(X0 + (math.log2(v) - math.log2(xlo)) / (math.log2(xhi) - math.log2(xlo)) * (X1 - X0))

    # 底部 x 轴（log2 刻度）
    d.line([(X0, Y1), (X1, Y1)], fill=INK, width=1.6)
    for t in (0.25, 0.5, 1, 2, 4, 8):
        xx = LX(t)
        d.line([(xx, Y1), (xx, Y1 + 8)], fill=INK, width=1.6)
        d.text((xx, Y1 + 20), f'{t:g}×', font=f(7.2), fill=INK, anchor='ma')
    d.text(((X0 + X1) / 2, Y1 + 64), 'fold change relative to the reference channel',
           font=f(7.5), fill=INK, anchor='ma')
    # 1.0 参考线 + 左边界
    d.line([(LX(1), Y0), (LX(1), Y1)], fill=(170, 178, 188), width=1.4)
    d.line([(X0, Y0), (X0, Y1)], fill=INK, width=1.6)

    # 四行
    for i, g in enumerate(genes):
        med, q1, q3, vmin, vmax = stats[g]
        yy = Y0 + (i + 0.5) / len(genes) * (Y1 - Y0)
        d.line([(LX(vmin), yy), (LX(vmax), yy)], fill=(150, 160, 172), width=2)
        base = RED if g == 'TECR' else BLUE
        d.line([(LX(q1), yy), (LX(q3), yy)], fill=base, width=9)
        deep = (150, 32, 32) if g == 'TECR' else (26, 66, 116)
        d.line([(LX(med), yy - 4), (LX(med), yy + 4)], fill=deep, width=3)
        d.text((X0 - 12, yy), g, font=f(7.5, True), fill=INK, anchor='rm')

    # ================= 2d =================
    px = L + colw + gutter
    title(px + int(0.95 * CM), row_top[1], 'd', 'a small difference, not established')
    box = (px + int(0.95 * CM), row_top[1] + int(0.55 * CM), px + colw, row_top[1] + int(0.55 * CM) + hgt)
    grp = [('MSS', [fl(r['TECR']) for r in rows if r['MSI'] == 'MSS' and fl(r['TECR']) is not None]),
           ('MSI-H', [fl(r['TECR']) for r in rows if r['MSI'] == 'MSI-H' and fl(r['TECR']) is not None])]
    allv = [x for _, v in grp for x in v]
    X0, Y0, X1, Y1 = axes(d, box, (0, 2), (min(allv) - 0.18, max(allv) + 0.55),
                          [], [-0.5, 0, 0.5, 1], None)

    def DY(v): return int(Y1 - (v - (min(allv) - 0.18)) / ((max(allv) + 0.55) - (min(allv) - 0.18)) * (Y1 - Y0))

    for i, (name, v) in enumerate(grp):
        cx = X0 + (i + 0.5) / 2 * (X1 - X0)
        hw = (X1 - X0) / 2 * 0.17
        a1, a2, a3 = q(v, 0.25), q(v, 0.5), q(v, 0.75)
        d.line([(cx, DY(a3)), (cx, DY(max(v)))], fill=BLUE, width=1.4)
        d.line([(cx, DY(a1)), (cx, DY(min(v)))], fill=BLUE, width=1.4)
        for k, val in enumerate(sorted(v)):
            off = ((k * 37) % 11 - 5) / 5.0 * hw * 0.78
            d.ellipse([cx + off - 2.6, DY(val) - 2.6, cx + off + 2.6, DY(val) + 2.6],
                      fill=(168, 196, 222))
        d.rectangle([cx - hw, DY(a3), cx + hw, DY(a1)], outline=BLUE, width=1.6)
        d.line([(cx - hw, DY(a2)), (cx + hw, DY(a2))], fill=(24, 60, 108), width=3)
        d.line([(cx, Y1), (cx, Y1 + 8)], fill=INK, width=1.6)
        d.text((cx, Y1 + 20), name, font=f(7.5, True), fill=INK, anchor='ma')
    e2, om2, fv, pv, dv, nn = group_stats(grp[0][1], grp[1][1])
    # 两行统计加白色底衬：y = 1 的网格线原本从第二行文字中穿过
    _lab2 = f'p = {pv:.3f}, d = {dv:.2f}'.replace('-', '−') + f', n = {nn}'
    for _t, _yy, _ft, _fc in ((f'η² = {e2:.3f}', Y0 + 22, f(8.2, True), INK),
                              (_lab2, Y0 + 64, f(6.8), MUTE)):
        _bb = d.d.textbbox((X1 - 12, _yy), _t, font=_ft, anchor='ra')
        d.rectangle([_bb[0] - 8, _bb[1] - 5, X1 + 2, _bb[3] + 5], fill=(255, 255, 255))
        d.text((X1 - 12, _yy), _t, font=_ft, fill=_fc, anchor='ra')
    print(f'  2d: eta2={e2:.4f} omega2={om2:.4f} F={fv:.3f} p={pv:.4f} d={dv:+.3f} n={nn}')
    d.text(((X0 + X1) / 2, Y1 + 64), 'TECR protein (log₂)', font=f(7.5), fill=INK, anchor='ma')

    p = os.path.join(HERE, 'Fig2.png')
    img.save(p, dpi=(DPI, DPI))
    print('saved', p, img.size)
    if os.environ.get('FIGCHECK'):
        _report()
    print(f'2a r={rp:.4f} n={len(pairs)}')
    print(f'2b SD={sd(prot):.4f} n={len(prot)}')
    for g in genes:
        m, a, b_, lo_, hi_ = stats[g]
        print(f'2c {g:8s} med={m:.3f} IQR={a:.3f}-{b_:.3f} range={lo_:.2f}-{hi_:.2f}')
    for n, v in grp:
        print(f'2d {n} n={len(v)} med={q(v,0.5):.3f}')


if __name__ == '__main__':
    main()
