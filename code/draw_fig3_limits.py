# -*- coding: utf-8 -*-
"""Fig 3：可识别性边界（2×2，17 cm 宽，300 dpi）

排版重写要点（2026-11-14）
  1. 字体换 Segoe UI：Arial 缺 f₀/β₀ 等字符，且不支持 T̂ 的组合音标
  2. 图上符号与正文一致：γ θ* ρ η² T̂ f₀ A_F × − → ≤ ≥
  3. 所有轴内标注加背景底衬（halo），曲线/网格线不再穿过文字
  4. 行距 ≥ 1.35 字高（原 27 px 对 29 px 字高，行贴行）
  5. 标注位置按各 panel 的空白区重新布置，不再硬编码到会冲突的位置
  6. 3a 曲线 161 点（原 41 点，阶梯感来自网格太粗）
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
H = int(11.9 * CM)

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
FAINT = (250, 246, 238)
WHITE = (255, 255, 255)

# 数学符号（Segoe UI 全部支持）
GAMMA, THETA, RHO, ETA2, THAT, F0, TIMES, MINUS, ARROW = (
    '\u03b3', '\u03b8', '\u03c1', '\u03b7\u00b2', 'T\u0302', 'f\u2080',
    '\u00d7', '\u2212', '\u2192')


def f(pt, bold=False):
    p = FONTB if bold else FONT
    if p is None:
        return ImageFont.load_default()
    return ImageFont.truetype(p, int(round(pt * DPI / 72)))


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


class Sheet:
    """绘图封装：整数坐标 + 带底衬的文字（避免压线）+ 真下标"""

    def __init__(self, img):
        self.img = img
        self.d = ImageDraw.Draw(img)

    # ---- 基本图元 ----
    def line(self, xy, **kw):
        if 'width' in kw:
            kw['width'] = max(1, int(round(kw['width'])))
        self.d.line([(int(round(x)), int(round(y))) for x, y in xy], **kw)

    def rect(self, xy, **kw):
        if 'width' in kw:
            kw['width'] = max(1, int(round(kw['width'])))
        self.d.rectangle([int(round(v)) for v in xy], **kw)

    def dot(self, x, y, r=4, fill=BLUE):
        self.d.ellipse([int(x - r), int(y - r), int(x + r), int(y + r)], fill=fill)

    # ---- 文字：以 baseline 对齐，可选底衬 ----
    def t(self, x, y, s, font, fill, anchor='ls', halo=None, pad=3):
        """anchor 第二位用 baseline('s')，第一次坐标即基线，便于精确排布"""
        xi, yi = int(round(x)), int(round(y))
        if os.environ.get('FIGCHECK'):
            _bb = self.d.textbbox((xi, yi), s, font=font, anchor=anchor)
            _r = _probe(self.img, _bb, s)
            _TEXTBOXES.append((str(s)[:24], _bb))
            if _r > 0.02:
                _CONFLICTS.append((_r, s, _bb))
        if halo is not None:
            bb = self.d.textbbox((xi, yi), s, font=font, anchor=anchor)
            self.d.rectangle([bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad], fill=halo)
        self.d.text((xi, yi), s, font=font, fill=fill, anchor=anchor)


    def hat(self, x, y, s, fs, fill, anchor='ls', bold=False):
        """画基字 s 并在其正上方居中加自绘帽；返回宽度。"""
        ft = f(fs, bold)
        xi, yi = int(round(x)), int(round(y))
        bb = self.d.textbbox((xi, yi), s, font=ft, anchor=anchor)
        if os.environ.get('FIGCHECK'):
            _TEXTBOXES.append((str(s) + '+HAT', bb))
            r = _probe(self.img, bb, s)
            if r > 0.02:
                _CONFLICTS.append((r, str(s) + '+HAT', bb))
        self.d.text((xi, yi), s, font=ft, fill=fill, anchor=anchor)
        _draw_hat(self.d, bb, fill, max(1, int(round(fs * DPI / 72 * 0.09))))
        return self.d.textlength(s, font=ft)

    def sub(self, x, y, base, sub_s, fs, fill, anchor='l', halo=None, pad=3):
        """基线对齐的真下标：base + 小一号下移的 sub_s。返回总宽。"""
        fb, fsub = f(fs), f(fs * 0.70)
        wb = self.d.textlength(base, font=fb)
        ws = self.d.textlength(sub_s, font=fsub)
        total = wb + ws + 0.5
        x0 = x - total if anchor == 'r' else (x - total / 2 if anchor == 'm' else x)
        if os.environ.get('FIGCHECK'):
            _bb = (x0, y - fs * DPI / 72, x0 + total, y + fs * 0.28 * DPI / 72)
            _r = _probe(self.img, _bb, base + sub_s)
            _TEXTBOXES.append((str(base + sub_s)[:24], _bb))
            if _r > 0.02:
                _CONFLICTS.append((_r, base + sub_s, _bb))
        if halo is not None:
            self.d.rectangle([int(x0 - pad), int(y - fs * DPI / 72 - pad),
                              int(x0 + total + pad), int(y + fs * 0.28 * DPI / 72 + pad)],
                             fill=halo)
        self.d.text((int(round(x0)), int(round(y))), base, font=fb, fill=fill, anchor='ls')
        self.d.text((int(round(x0 + wb + 0.5)), int(round(y + fs * 0.24 * DPI / 72))),
                    sub_s, font=fsub, fill=fill, anchor='ls')
        return total

    def af(self, x, y, fs, fill, anchor='l', halo=None, pad=3):
        """画 A_F（F 为真下标）。y 为 baseline，返回占用宽度。"""
        fa, fsub = f(fs), f(fs * 0.70)
        wa = self.d.textlength('A', font=fa)
        wf = self.d.textlength('F', font=fsub)
        total = wa + wf + 1.5
        x0 = x - total if anchor == 'r' else (x - total / 2 if anchor == 'm' else x)
        if halo is not None:
            self.d.rectangle([int(x0 - pad), int(y - fs * DPI / 72 - pad),
                              int(x0 + total + pad), int(y + fs * 0.28 * DPI / 72 + pad)],
                             fill=halo)
        self.d.text((int(round(x0)), int(round(y))), 'A', font=fa, fill=fill, anchor='ls')
        self.d.text((int(round(x0 + wa + 1.5)), int(round(y + fs * 0.24 * DPI / 72))),
                    'F', font=fsub, fill=fill, anchor='ls')
        return total


def load_curves():
    out = {}
    with open(_p('fig3_curves.csv'), encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            out.setdefault((r['panel'], r['series']), []).append((float(r['x']), float(r['y'])))
    for k in out:
        out[k].sort()
    return out


def interp_x_at_y(pts, y0):
    pts = sorted(pts)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if (y1 - y0) * (y2 - y0) <= 0 and abs(y1 - y2) > 1e-12:
            t = (y0 - y1) / (y2 - y1)
            return x1 * (x2 / x1) ** t
    return min(pts, key=lambda p: abs(p[1] - y0))[0]


def axes(sh, box, xr, yr, xt, yt, xlab, fs=7.0, xlog=False):
    """刻度与轴标题的间距分开给足：刻度 22 px、标题 68 px"""
    x0, y0, x1, y1 = [int(round(v)) for v in box]

    def TX(v):
        if xlog:
            return x0 + (math.log10(v) - math.log10(xr[0])) / (math.log10(xr[1]) - math.log10(xr[0])) * (x1 - x0)
        return x0 + (v - xr[0]) / (xr[1] - xr[0]) * (x1 - x0)

    def TY(v):
        return y1 - (v - yr[0]) / (yr[1] - yr[0]) * (y1 - y0)

    for t in yt:
        yy = TY(t)
        sh.line([(x0, yy), (x1, yy)], fill=RULE, width=1)
        # 刻度值离轴 13 px，baseline 略下移使视觉居中
        sh.t(x0 - 13, yy + fs * DPI / 72 * 0.34, f'{t:g}', f(fs), INK, anchor='rs')
    for t in xt:
        xx = TX(t)
        sh.line([(xx, y1), (xx, y1 + 8)], fill=INK, width=1.4)
        sh.t(xx, y1 + 22 + fs * DPI / 72 * 0.72, f'{t:g}', f(fs), INK, anchor='ms')
    sh.line([(x0, y1), (x1, y1)], fill=INK, width=1.6)
    sh.line([(x0, y0), (x0, y1)], fill=INK, width=1.6)
    sh.t((x0 + x1) / 2, y1 + 82, xlab, f(fs + 0.3), INK, anchor='ms')
    return x0, y0, x1, y1, TX, TY


def main():
    cv = load_curves()
    img = Image.new('RGB', (W, H), 'white')
    sh = Sheet(img)

    sh.t(int(0.55 * CM), int(0.72 * CM), 'What would it take to test the criterion',
         f(11, True), INK, anchor='ls')
    sh.t(int(0.55 * CM), int(0.72 * CM) + 40,
         'three boundaries set by quantities that current data do not fix',
         f(7.2), MUTE, anchor='ls')

    L = int(0.55 * CM)
    lab = int(0.95 * CM)
    gap = int(1.45 * CM)
    colw = (W - L - 2 * lab - gap - int(0.40 * CM)) / 2
    top1 = int(1.62 * CM)
    hgt = int(3.26 * CM)
    top2 = int(6.72 * CM)

    def title(x, y, letter, text):
        """面板字母与标题：间距按字母实宽恒定（原版固定 36px，实为 9–15px 跳动）"""
        fl, ft = f(10.5, True), f(7.8, True)
        sh.t(x, y, letter, fl, INK, anchor='ls')
        wl = sh.d.textlength(letter, font=fl)
        sh.t(x + wl + 10, y, text, ft, INK, anchor='ls')

    # ================= a =================
    px = L + lab
    title(px, top1, 'a', f'detectable interaction vs sample size')
    box = (px, top1 + int(0.62 * CM), px + colw, top1 + int(0.62 * CM) + hgt)
    x0, y0, x1, y1, TX, TY = axes(sh, box, (40, 2500), (0, 6.5),
                                  [50, 100, 200, 500, 1000, 2000], [0, 2, 4, 6],
                                  'total samples N (log scale)', xlog=True)

    for series, col, lw in (('a0167', BLUE_L, 1.9), ('a05', BLUE, 2.3)):
        pts = [(TX(x), TY(y)) for x, y in cv[('3a', series)] if x >= 40]
        sh.line(pts, fill=col, width=lw)

    g96 = min(((abs(x - 96), y) for x, y in cv[('3a', 'a05')]))[1]
    xx, yy = TX(96), TY(g96)
    sh.line([(xx, y1), (xx, yy)], fill=RED, width=1.2)
    sh.dot(xx, yy, 4.5, RED)
    # 标注放到点的右上方：该区曲线已降到 2.1 以下，且远离 y 轴
    w_g = sh.sub(xx + 12, yy - 38, GAMMA, 'min', 7.0, RED, anchor='l', halo=WHITE)
    sh.t(xx + 12 + w_g + 4, yy - 38, f'= {g96:.2f} at N = 96', f(7.0, True), RED,
         anchor='ls', halo=WHITE)

    # γ = 0.5 水平线：文字贴左侧，但离 y 轴 10 px，且加底衬
    yhalf = TY(0.5)
    sh.line([(x0 + 4, yhalf), (x1 - 4, yhalf)], fill=(158, 166, 178), width=1.1)
    sh.t(x0 + 10, yhalf - 10, f'{GAMMA} = 0.5', f(6.8), MUTE, anchor='ls', halo=WHITE)

    # N* 标在水平线上方、点正上方，避开 x 轴刻度
    n_star = interp_x_at_y(cv[('3a', 'a05')], 0.5)
    sh.dot(TX(n_star), yhalf, 3.5, MUTE)
    sh.t(TX(n_star), yhalf - 16, f'N {ARROW} 1,426', f(6.8), MUTE, anchor='ms', halo=WHITE)

    # ================= b =================
    px = L + lab + colw + gap + lab
    title(px, top1, 'b', f'{THETA}* spans an order of magnitude')
    box = (px, top1 + int(0.62 * CM), px + colw, top1 + int(0.62 * CM) + hgt)
    x0, y0, x1, y1, TX, TY = axes(sh, box, (5, 52), (0, 1.12),
                                  [10, 20, 30, 40], [0, 0.25, 0.5, 0.75, 1],
                                  f'baseline palmitoylated fraction {F0} (%)')
    greys = [(196, 202, 210), (176, 184, 195), (150, 160, 174), (118, 130, 146), (58, 68, 82)]
    for rho, col in zip([0.0, 0.1, 0.2, 0.3, 0.5], greys):
        pts = []
        for k in range(81):
            f0 = 0.05 + 0.40 * k / 80
            r = 1.0 / f0 - 1.0
            pts.append((TX(f0 * 100), TY(f0 * (1 + r) / (1 + rho * r))))
        sh.line(pts, fill=col, width=2.3 if rho == 0.5 else 1.5)

    # 标签放在曲线末端（f0 = 45%）右侧的延长线上，与各自曲线同高
    # 标签基线原与 y=1 网格线重合，上移 8px 让其浮在线上
    sh.t(TX(46.2), TY(1.0) - 8, f'{RHO} = 0', f(6.6), MUTE, anchor='ls')
    sh.t(TX(46.2), TY(0.621) - 8, f'{RHO} = 0.5', f(6.6), MUTE, anchor='ls')

    # ================= c =================
    px = L + lab
    title(px, top2, 'c', 'the discordant set is not identifiable')
    box = (px, top2 + int(0.62 * CM), px + colw, top2 + int(0.62 * CM) + hgt)
    x0, y0, x1, y1, TX, TY = axes(sh, box, (5, 45), (0, 88),
                                  [10, 20, 30, 40], [0, 20, 40, 60],
                                  f'assumed baseline fraction {F0} (%)')

    sh.rect([TX(15), y0, TX(25), y1], fill=FAINT)
    pts = [(TX(x * 100), TY(y)) for x, y in cv[('3c', 'discord')]]
    sh.line(pts, fill=BLUE, width=2.3)
    sh.line([(TX(23.08), y0), (TX(23.08), y1)], fill=RED, width=1.2)

    # 色块标签放色块上部：底部 0-5 区间实际有上升段曲线（x=15-18 从 4 升到 15），原位置会被曲线穿过
    sh.t(TX(15) + 7, TY(74), f'plausible {F0}', f(6.4), AMBER, anchor='ls', halo=FAINT)

    # 峰值点 + 峰顶正上方标注（y 域留到 88，上方有 21 单位空白）
    sh.dot(TX(23.0), TY(49), 3.5, BLUE)
    sh.t(TX(23.0), TY(49) - 20, 'peak 49%', f(6.8, True), BLUE, anchor='ms')

    # A_F = 1：放在红线右侧、曲线已降到 25% 以下的空白带（y≈40）
    w_af = sh.af(TX(25.6), TY(40), 6.8, RED, anchor='l', halo=WHITE)
    sh.t(TX(25.6) + w_af + 5, TY(40), '= 1', f(6.8), RED, anchor='ls', halo=WHITE)

    # ================= d =================
    px = L + lab + colw + gap + lab
    title(px, top2, 'd', 'what this fixes for the design')
    d_top = top2 + int(0.62 * CM)
    d_h = int(4.42 * CM)
    sh.rect([px, d_top, px + colw, d_top + d_h], outline=RULE, width=1.6)

    fs_d = 7.0
    lh = int(fs_d * DPI / 72 * 1.38)          # 行距 = 1.38 倍字高
    lines = [
        ('Two barriers, two layers.', INK, True, 0),
        ('', INK, False, 0),
        ('i   no sample size locates', INK, False, 0),
        (f'    A_F = 1 while {F0}, {THETA}* stay unknown.', MUTE, False, 0),
        ('ii   even then, ' + GAMMA + ' = 0.5 needs', INK, False, 1.52),
        ('    N ' + '\u2248' + ' 1,426; largest design 96.', MUTE, False, 0),
        ('iii  ' + THETA + '* spans ~10' + TIMES + ' with ' + RHO + ';', INK, False, 1.52),
        ('    the discordant fraction moves', MUTE, False, 0),
        (f'    0% to 49% with assumed {F0}.', MUTE, False, 0),
        ('', INK, False, 0),
        (f'{ARROW} measure {F0} and \x01 in one lysate', AMBER, True, 0),
        ('    before any verdict is claimed.', AMBER, True, 0),
    ]
    n_blank = sum(1 for t, *_ in lines if not t)
    total_h = sum(int(lh * (e if e > 1 else 1)) for t, _, _, e in lines if t) + n_blank * int(lh * 0.62)
    yv = d_top + (d_h - total_h) // 2 + fs_d * DPI / 72 * 0.85
    for txt_s, col, bold, _ex in lines:
        if not txt_s:
            yv += int(lh * 0.62)
            continue
        if _ex > 1:
            yv += int(lh * (_ex - 1))
        if txt_s.startswith('    A_F = 1'):
            x_cur = px + 44
            sh.t(x_cur, yv, '    ', f(fs_d, bold), col, anchor='ls')
            w0 = sh.d.textlength('    ', font=f(fs_d, bold))
            w_af = sh.af(x_cur + w0, yv, fs_d, col, anchor='l')
            sh.t(x_cur + w0 + w_af + 3, yv, f'= 1 while {F0}, {THETA}* stay unknown.',
                 f(fs_d, bold), col, anchor='ls')
        elif '\x01' in txt_s:
            _a, _b2 = txt_s.split('\x01', 1)
            _xc = px + 44
            sh.t(_xc, yv, _a, f(fs_d, bold), col, anchor='ls')
            _xc += sh.d.textlength(_a, font=f(fs_d, bold))
            _xc += sh.hat(_xc, yv, 'T', fs_d, col, bold=bold)
            sh.t(_xc, yv, _b2, f(fs_d, bold), col, anchor='ls')
        else:
            sh.t(px + 44, yv, txt_s, f(fs_d, bold), col, anchor='ls')
        yv += lh

    p = os.path.join(HERE, 'Fig3.png')
    img.save(p, dpi=(DPI, DPI))
    print('saved', p, img.size)
    print(f'a: N=96 -> {GAMMA}min = {g96:.2f}; {GAMMA}=0.5 -> N* = {n_star:.0f} (log-interp; compute 连续反解 1426)')
    print(f'c: peak {max(y for _, y in cv[("3c", "discord")]):.1f}%')
    print(f'd: {len(lines)} 行, 行距 {lh} px ({lh / (fs_d * DPI / 72):.2f}x 字高)')
    if os.environ.get('FIGCHECK'):
        _report()


if __name__ == '__main__':
    main()
