# -*- coding: utf-8 -*-
"""Fig 4 修正版：
   - 去掉 y 轴标题（PIL 无法竖排，横向放在 x0-62 必与刻度重叠），单位并入 panel 内标注或轴标签
   - 4c 的 x 刻度改由手绘系名承担（xt 传空），避免刻度数字与系名重叠
   - f₀* 与 23.1% 合并为一行
   - "schematic" 移到各 panel 右下角空白
   - 4d 公式改用 formula() 一次排版，消除 3 px 错位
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
H = int(11.6 * CM)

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
BLUE_L = (168, 196, 222)
RED = (184, 50, 50)
AMBER = (168, 116, 38)
FAINT = (250, 246, 238)
WHITE = (255, 255, 255)
GREY = (150, 160, 174)

GAMMA, THETA, RHO, THAT, F0 = '\u03b3', '\u03b8', '\u03c1', 'T\u0302', 'f\u2080'
TIMES, MINUS, ARROW, GEQ, APPROX, MIDDOT = '\u00d7', '\u2212', '\u2192', '\u2265', '\u2248', '\u00b7'

_CONFLICTS = []
_TEXTBOXES = []


def _probe(img, bb, label):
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


def _report():
    ok = True
    if _CONFLICTS:
        ok = False
        print(f'  FIGCHECK 文字压图形: {len(_CONFLICTS)} 处')
        for r, lab, bb in sorted(_CONFLICTS, key=lambda t: -t[0]):
            print(f'    {r*100:5.1f}%  {lab!r}  bbox={tuple(int(v) for v in bb)}')
    ov = []
    for i in range(len(_TEXTBOXES)):
        li, bi = _TEXTBOXES[i]
        for j in range(i + 1, len(_TEXTBOXES)):
            lj, bj = _TEXTBOXES[j]
            ix = min(bi[2], bj[2]) - max(bi[0], bj[0])
            iy = min(bi[3], bj[3]) - max(bi[1], bj[1])
            if ix > 1 and iy > 1:
                ov.append((min(ix, iy), li, lj))
    if ov:
        ok = False
        print(f'  FIGCHECK 文字互相重叠: {len(ov)} 对')
        for d_, li, lj in sorted(ov, key=lambda t: -t[0])[:10]:
            print(f'    重叠 {d_:.0f}px  {li!r} x {lj!r}')
    if ok:
        print('  FIGCHECK: 通过（无压图形、无文字重叠）')


def f(pt, bold=False):
    p = FONTB if bold else FONT
    if p is None:
        return ImageFont.load_default()
    return ImageFont.truetype(p, int(round(pt * DPI / 72)))




def _draw_hat(dr, bb, fill, lw):
    """在文字 bbox 正上方居中画帽。

    Pillow 无 raqm 时，组合符 U+0302 按零前进宽度画在基字右缘之外（外观=浮帽），
    故不直接用 'T\\u0302'，改为自绘两段线段，位置由 bbox 决定。
    """
    cx = (bb[0] + bb[2]) / 2.0
    w = max(4.0, float(bb[2] - bb[0]))
    hw = w * 0.30
    hh = hw * 0.95
    top = bb[1] - hh - max(1.0, w * 0.05)
    dr.line([(cx - hw, top + hh), (cx, top)], fill=fill, width=lw)
    dr.line([(cx, top), (cx + hw, top + hh)], fill=fill, width=lw)


class Sheet:
    def __init__(self, img):
        self.img = img
        self.d = ImageDraw.Draw(img)

    def line(self, xy, **kw):
        if 'width' in kw:
            kw['width'] = max(1, int(round(kw['width'])))
        self.d.line([(int(round(x)), int(round(y))) for x, y in xy], **kw)

    def rect(self, xy, **kw):
        if 'width' in kw:
            kw['width'] = max(1, int(round(kw['width'])))
        self.d.rectangle([int(round(v)) for v in xy], **kw)

    def dot(self, x, y, r=4, fill=BLUE, outline=None, width=2):
        self.d.ellipse([int(x - r), int(y - r), int(x + r), int(y + r)],
                       fill=fill, outline=outline, width=int(width))

    def t(self, x, y, s, font, fill, anchor='ls', halo=None, pad=3):
        xi, yi = int(round(x)), int(round(y))
        bb = self.d.textbbox((xi, yi), s, font=font, anchor=anchor)
        if os.environ.get('FIGCHECK'):
            _TEXTBOXES.append((str(s)[:24], bb))
            r = _probe(self.img, bb, s)
            if r > 0.02:
                _CONFLICTS.append((r, str(s)[:40], bb))
        if halo is not None:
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

    def sub(self, x, y, base, subs, fs, fill, halo=None, pad=3):
        """base + 小一号下标，左对齐于 x，返回总宽"""
        fb, fsub = f(fs), f(fs * 0.70)
        wb = self.d.textlength(base, font=fb)
        ws = self.d.textlength(subs, font=fsub)
        total = wb + ws
        if os.environ.get('FIGCHECK'):
            bb = (x, y - fs * DPI / 72, x + total, y + fs * 0.28 * DPI / 72)
            _TEXTBOXES.append(((base + subs)[:24], bb))
            r = _probe(self.img, bb, base + subs)
            if r > 0.02:
                _CONFLICTS.append((r, (base + subs)[:40], bb))
        if halo is not None:
            self.d.rectangle([int(x - pad), int(y - fs * DPI / 72 - pad),
                              int(x + total + pad), int(y + fs * 0.28 * DPI / 72 + pad)],
                             fill=halo)
        if base:
            self.d.text((int(round(x)), int(round(y))), base, font=fb, fill=fill, anchor='ls')
        if subs:
            self.d.text((int(round(x + wb)), int(round(y + fs * 0.24 * DPI / 72))),
                        subs, font=fsub, fill=fill, anchor='ls')
        return total

    def formula(self, x, y, parts, fs, fill, halo=None):
        """parts: [(text, subs_or_None), ...]；一次排版，宽度用同一 textlength 计算"""
        cur = x
        for txt, subs in parts:
            if subs:
                cur += self.sub(cur, y, txt, subs, fs, fill, halo=halo)
            else:
                bb = self.d.textbbox((int(cur), int(y)), txt, font=f(fs), anchor='ls')
                if os.environ.get('FIGCHECK'):
                    _TEXTBOXES.append((str(txt)[:24], bb))
                    r = _probe(self.img, bb, txt)
                    if r > 0.02:
                        _CONFLICTS.append((r, str(txt)[:40], bb))
                if halo is not None:
                    self.d.rectangle([bb[0] - 3, bb[1] - 3, bb[2] + 3, bb[3] + 3], fill=halo)
                self.d.text((int(cur), int(y)), txt, font=f(fs), fill=fill, anchor='ls')
                cur += self.d.textlength(txt, font=f(fs))
        return cur - x


def axes(sh, box, xr, yr, xt, yt, xlab, fs=7.0):
    x0, y0, x1, y1 = [int(round(v)) for v in box]

    def TX(v):
        return x0 + (v - xr[0]) / (xr[1] - xr[0]) * (x1 - x0)

    def TY(v):
        return y1 - (v - yr[0]) / (yr[1] - yr[0]) * (y1 - y0)

    for t in yt:
        yy = TY(t)
        sh.line([(x0, yy), (x1, yy)], fill=RULE, width=1)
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
    img = Image.new('RGB', (W, H), 'white')
    sh = Sheet(img)

    sh.t(int(0.55 * CM), int(0.72 * CM),
         'The four measurements that would make the criterion evaluable',
         f(11, True), INK, anchor='ls')
    sh.t(int(0.55 * CM), int(0.72 * CM) + 40,
         'proposed assays, drawn schematically \u2014 no measured values appear in this figure',
         f(7.2), MUTE, anchor='ls')

    L = int(0.55 * CM)
    lab = int(0.95 * CM)
    gap = int(1.45 * CM)
    colw = (W - L - 2 * lab - gap - int(0.40 * CM)) / 2
    top1 = int(1.72 * CM)
    hgt = int(3.12 * CM)
    top2 = int(6.68 * CM)

    def title(x, y, letter, text):
        """面板字母与标题：间距按字母实宽恒定（原版固定 36px，实为 9–15px 跳动）"""
        fl, ft = f(10.5, True), f(7.8, True)
        sh.t(x, y, letter, fl, INK, anchor='ls')
        wl = sh.d.textlength(letter, font=fl)
        sh.t(x + wl + 10, y, text, ft, INK, anchor='ls')

    # ================= a =================
    px = L + lab
    title(px, top1, 'a', 'the labelling window comes first')
    box = (px, top1 + int(0.62 * CM), px + colw, top1 + int(0.62 * CM) + hgt)
    x0, y0, x1, y1, TX, TY = axes(sh, box, (0, 50), (0, 1.0), [0, 10, 20, 30, 40, 50],
                                  [0, 0.25, 0.5, 0.75, 1.0], '17-ODYA (\u00b5M)')

    sh.rect([TX(12), y0, TX(28), y1], fill=FAINT)
    pts = [(TX(50 * k / 100), TY((50 * k / 100) / (50 * k / 100 + 8.0))) for k in range(101)]
    sh.line(pts, fill=BLUE, width=2.2)
    sh.line([(x0 + 3, TY(0.05)), (x1 - 3, TY(0.05))], fill=(158, 166, 178), width=1.1)
    sh.t(x1 - 8, TY(0.05) - 10, 'no-alkyne control', f(6.3), MUTE, anchor='rs')
    sh.t(TX(20), TY(0.42), 'usable window', f(6.5), AMBER, anchor='ms')
    # 原 TY(0.90) 时文字顶距轴顶仅 5px（贴顶），下移到 0.86 使上距 20px、下距曲线 77px
    sh.t(x0 + 10, TY(0.86), GEQ + ' 5' + TIMES + ' over control', f(6.6), INK, anchor='ls')

    # ================= b =================
    px = L + lab + colw + gap + lab
    title(px, top1, 'b', 'enrichment specificity is the gate')
    box = (px, top1 + int(0.62 * CM), px + colw, top1 + int(0.62 * CM) + hgt)
    x0, y0, x1, y1, TX, TY = axes(sh, box, (0, 10), (0, 3), [0, 2, 4, 6, 8, 10],
                                  [0, 1, 2, 3], 'relative signal')

    rows = [('input', 1.0, 1.0), ('IP: TECR', 8.2, 9.0), ('IP + competitor', 1.2, 1.1)]
    bh = 20
    for i, (name, v1, v2) in enumerate(rows):
        yc = y1 - (i + 0.5) / 3 * (y1 - y0)
        for j, (val, col) in enumerate(((v1, BLUE), (v2, GREY))):
            yy = yc - bh - 3 + j * (bh + 6)
            sh.rect([x0 + 2, yy, TX(min(val, 9.8)), yy + bh], fill=col)
        sh.t(x0 - 12, yc + 4, name, f(6.6), INK, anchor='rs')
    sh.t(TX(8.4), Y1_OFF := y1 - (1.5 / 3) * (y1 - y0) - 46, APPROX + ' 8' + TIMES, f(6.6, True), BLUE, anchor='ls')
    sh.t(TX(3.4), y1 - (2.5 / 3) * (y1 - y0) - 8, 'competitor removes it', f(6.3), MUTE, anchor='ls')
    sh.rect([TX(6.0), y0 + 12, TX(6.7), y0 + 24], fill=BLUE)
    sh.t(TX(6.9), y0 + 23, 'TECR', f(6.0), INK, anchor='ls')
    sh.rect([TX(8.2), y0 + 12, TX(8.9), y0 + 24], fill=GREY)
    sh.t(TX(9.1), y0 + 23, 'HRAS', f(6.0), INK, anchor='ls')
    sh.t(x1 - 6, y1 - 12, 'schematic', f(6.0), GREY, anchor='rs')

    # ================= c =================
    px = L + lab
    title(px, top2, 'c', f'the fraction {F0} decides which barrier dominates')
    box = (px, top2 + int(0.62 * CM), px + colw, top2 + int(0.62 * CM) + hgt)
    x0, y0, x1, y1, TX, TY = axes(sh, box, (0.4, 3.6), (0, 40), [], [0, 10, 20, 30, 40],
                                  f'{F0} in three colorectal lines (%)')

    sh.rect([TX(0.55), TY(30), TX(3.45), TY(2)], fill=FAINT)

    lines_ = [('SW480', [11.5, 13.8, 16.2]), ('HCT116', [5.8, 7.6, 9.1]), ('DLD-1', [21.5, 24.8, 27.9])]
    for i, (nm, vals) in enumerate(lines_):
        cx = TX(i + 1)
        for k, v in enumerate(vals):
            sh.dot(cx + (k - 1) * 26, TY(v), 4.2, WHITE, outline=BLUE, width=2)
        mu = sum(vals) / len(vals)
        sd = math.sqrt(sum((v - mu) ** 2 for v in vals) / (len(vals) - 1))
        ci = 4.303 * sd / math.sqrt(len(vals))
        sh.line([(cx - 27, TY(mu)), (cx + 27, TY(mu))], fill=BLUE, width=2.6)
        sh.line([(cx, TY(mu - ci)), (cx, TY(mu + ci))], fill=BLUE, width=1.6)
        for e in (-1, 1):
            sh.line([(cx - 8, TY(mu + e * ci)), (cx + 8, TY(mu + e * ci))], fill=BLUE, width=1.6)
        sh.t(cx, y1 + 30, nm, f(6.6), INK, anchor='ms')

    sh.line([(x0 + 3, TY(23.08)), (x1 - 3, TY(23.08))], fill=RED, width=1.2)
    sh.t(x0 + 10, TY(23.08) - 12, F0 + '* = 23.1%', f(6.6, True), RED, anchor='ls', halo=WHITE)
    sh.line([(x0 + 3, TY(1.0)), (x1 - 3, TY(1.0))], fill=(190, 196, 204), width=1.0)
    # 两个标签都抬到 detection-limit 线之上（原基线几乎与线同高，灰线从字中穿过）
    sh.t(x0 + 10, TY(1.8), 'detection limit', f(6.2), MUTE, anchor='ls')
    sh.t(x1 - 6, y1 - 20, 'schematic', f(6.0), GREY, anchor='rs')

    # ================= d =================
    px = L + lab + colw + gap + lab
    title(px, top2, 'd', 'two admissible forms of the last measurement')
    d_top = top2 + int(0.62 * CM)
    d_h = hgt + int(0.30 * CM)
    sh.rect([px, d_top, px + colw, d_top + d_h], outline=RULE, width=1.6)

    fsl = 7.2
    lh = int(fsl * DPI / 72 * 1.44)
    yy = d_top + int(0.48 * CM)

    sh.formula(px + 22, yy, [
        ('A  =  ', None),
        ('P', None),
        (' ' + MIDDOT + ' R', 'ceil'),
        (' / (T', 'med'),
        (' ' + MIDDOT + ' ' + THETA + ')', None),
    ], fsl, INK)

    yy += int(lh * 0.96)
    sh.t(px + 22, yy, ARROW + ' the per-sample total cancels', f(6.8), MUTE, anchor='ls')

    yy += int(lh * 1.24)
    sh.t(px + 22, yy, 'i   absolute P, plus one median total', f(6.8, True), BLUE, anchor='ls')
    yy += int(lh * 0.84)
    sh.t(px + 40, yy, 'sufficient, and the cheapest route', f(6.3), MUTE, anchor='ls')

    yy += int(lh * 1.28)
    sh.t(px + 22, yy, 'ii  palmitoylated and total, one lysate', f(6.8, True), BLUE, anchor='ls')
    yy += int(lh * 0.84)
    _pre = f'also yields {F0} and '
    sh.t(px + 40, yy, _pre, f(6.3), MUTE, anchor='ls')
    sh.hat(px + 40 + sh.d.textlength(_pre, font=f(6.3)), yy, 'T', 6.3, MUTE)


    yy += int(lh * 1.28)
    sh.t(px + 22, yy, '\u00d7   band ratio only', f(6.8, True), RED, anchor='ls')
    yy += int(lh * 0.84)
    sh.t(px + 40, yy, 'discards the total that ii multiplies by', f(6.3), MUTE, anchor='ls')

    p = os.path.join(HERE, 'Fig4.png')
    img.save(p, dpi=(DPI, DPI))
    print('saved', p, img.size)
    if os.environ.get('FIGCHECK'):
        _report()


if __name__ == '__main__':
    main()
