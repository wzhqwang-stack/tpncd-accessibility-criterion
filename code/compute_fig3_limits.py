# -*- coding: utf-8 -*-
"""Fig 3 的计算：可识别性边界三格

3a  最小可检测交互 gamma_min 随总样本量 N 的曲线（logistic 交互项，Fisher 信息 + power）
3b  theta* = f0*R_ceil(rho) 的部分识别带（f0 未知时的可行域）
3c  两口径分歧集比例随 f0 的变化（用 CPTAC 的 TECR 蛋白经验分布作 That）

纯标准库。输出 fig3_data.csv + 控制台诊断。
"""
import csv, math, os

HERE = os.path.dirname(os.path.abspath(__file__))

def _p(name):
    """在多个可能位置查找输入文件：同目录 → ../data/ → ../"""
    for cand in (os.path.join(HERE, name),
                 os.path.join(HERE, '..', 'data', name),
                 os.path.join(HERE, '..', name)):
        if os.path.exists(cand):
            return os.path.normpath(cand)
    return os.path.join(HERE, name)

FIG2 = _p('fig2_data.csv')

# ---------------- 判据内核（与 gate_math_v2.py 一致） ----------------
def r_ceil(f0, rho):
    r = 1.0 / f0 - 1.0
    return (1.0 + r) / (1.0 + rho * r)


def A_f(f0, rho, th):
    return f0 * r_ceil(f0, rho) / th


def theta_star(f0, rho):
    """A_F = 1 的临界阈值"""
    return f0 * r_ceil(f0, rho)


# ---------------- 线性代数：4x4 求逆 ----------------
def inv4(m):
    n = 4
    a = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(m)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(a[r][col]))
        if abs(a[piv][col]) < 1e-14:
            raise ZeroDivisionError('奇异矩阵')
        a[col], a[piv] = a[piv], a[col]
        pv = a[col][col]
        a[col] = [v / pv for v in a[col]]
        for r in range(n):
            if r != col and a[r][col] != 0.0:
                f = a[r][col]
                a[r] = [vr - f * vc for vr, vc in zip(a[r], a[col])]
    return [row[n:] for row in a]


def expit(z):
    if z > 40:
        return 1.0
    if z < -40:
        return 0.0
    return 1.0 / (1.0 + math.exp(-z))


def norm_ppf(p):
    """标准正态分位数（Abramowitz-Stegun 26.2.23 有理逼近）"""
    if p <= 0 or p >= 1:
        raise ValueError
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        # 用 erf 近似算 CDF
        c = 0.5 * (1 + math.erf(mid / math.sqrt(2)))
        if c < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ---------------- 3a：gamma_min vs N ----------------
DOSE_LEVELS = [-1.0, -0.5, 0.0, 0.5, 1.0]      # log10 剂量（中心化）
T_HALF = 0.5                                    # x_T ∈ {-0.5, +0.5} 即 1x / 2x（log2 中心化）
BETA0, BETA_D, BETA_T = -0.5, 1.2, 0.0


def cells(n_rep, t_half=None):
    """返回设计点列表 [(x_d, x_T)]，每格 n_rep 个。

    t_half 是 T̂ 对比的半宽（log2 尺度）：2 倍 -> 0.5，4 倍 -> 1.0，8 倍 -> 1.5。
    省略时用模块默认的 2 倍对比。
    """
    if t_half is None:
        t_half = T_HALF
    return [(xd, xt) for xd in DOSE_LEVELS for xt in (-t_half, t_half) for _ in range(n_rep)]


def se_gamma(pts, gamma):
    """给定设计点与真值 gamma，返回 gamma 的渐近标准误"""
    info = [[0.0] * 4 for _ in range(4)]
    for xd, xt in pts:
        z = BETA0 + BETA_D * xd + BETA_T * xt + gamma * xd * xt
        p = expit(z)
        w = p * (1 - p)
        x = (1.0, xd, xt, xd * xt)
        for i in range(4):
            for j in range(4):
                info[i][j] += w * x[i] * x[j]
    cov = inv4(info)
    return math.sqrt(cov[3][3])


def gamma_min(N_total, alpha, power=0.80, t_half=None):
    """求 power=target 的最小可检测 gamma（二分；SE 随 gamma 弱变）"""
    n_rep = max(1, int(round(N_total / 10.0)))
    pts = cells(n_rep, t_half)
    z_a = norm_ppf(1 - alpha / 2)
    z_b = norm_ppf(power)

    def pw(g):
        se = se_gamma(pts, g)
        return 1 - norm_ppf(0 if False else 0.5) if False else None  # placeholder

    # power ≈ Φ(g/SE − z_a)；求 g 使 = power
    lo, hi = 1e-4, 6.0
    for _ in range(60):
        mid = (lo + hi) / 2
        se = se_gamma(pts, mid)
        z = mid / se - z_a
        p_pow = 0.5 * (1 + math.erf(z / math.sqrt(2)))
        if p_pow < power:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2, se_gamma(pts, (lo + hi) / 2), n_rep


# ---------------- 3b：theta* 部分识别 ----------------
def theta_star_band(f0_lo, f0_hi, rhos):
    """返回 {rho: [(f0, theta*), ...]} 采样"""
    out = {}
    n = 60
    for rho in rhos:
        pts = []
        for k in range(n + 1):
            f0 = f0_lo + (f0_hi - f0_lo) * k / n
            pts.append((f0, theta_star(f0, rho)))
        out[rho] = pts
    return out


# ---------------- 3c：分歧集比例 ----------------
def load_that():
    """T̂ 以队列中位为参照（论文 2.2 的定义）：T̂ = 1 即中位肿瘤。
    矩阵本身的中位为 1.0935，故先取 2^log2 再除以中位。"""
    vals = []
    with open(FIG2, encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            try:
                v = float(r['TECR'])
            except (TypeError, ValueError):
                continue
            vals.append(2.0 ** v)          # log2 → 倍数
    vals.sort()
    n = len(vals)
    med = (vals[n // 2 - 1] + vals[n // 2]) / 2.0 if n % 2 == 0 else vals[n // 2]
    return [v / med for v in vals]       # 归一到队列中位


def discordance(f0, rho, th, That):
    """两口径结论相反的比例
    分数口径可及 = A_F >= 1；绝对量口径可及 = A_F * That >= 1
    """
    a = A_f(f0, rho, th)
    frac_ok = a >= 1.0
    n_dis = 0
    for t in That:
        abs_ok = a * t >= 1.0
        if abs_ok != frac_ok:
            n_dis += 1
    return n_dis / len(That), a


def grid_convergence(f0_lo=0.05, f0_hi=0.45, rho_lo=0.0, rho_hi=0.5):
    """验证 theta* 的极值与网格密度无关。

    theta* 对 f0 递减、对 rho 递减，因此极值必在矩形角点；
    只要网格包含角点，任何更密的网格给出同样的 min/max。
    返回 (lo_coarse, hi_coarse, lo_fine, hi_fine, max_abs_diff)。
    """
    def extremes(n_f0, n_rho):
        lo, hi = float('inf'), float('-inf')
        for i in range(n_f0 + 1):
            f0 = f0_lo + (f0_hi - f0_lo) * i / n_f0
            for j in range(n_rho + 1):
                rho = rho_lo + (rho_hi - rho_lo) * j / n_rho
                ts = theta_star(f0, rho)
                lo = min(lo, ts)
                hi = max(hi, ts)
        return lo, hi

    lo_c, hi_c = extremes(60, 4)        # 61 x 5，主分析口径
    lo_f, hi_f = extremes(200, 100)     # 201 x 101，密网格
    # 解析角点
    lo_a = theta_star(f0_lo, rho_hi)
    hi_a = theta_star(f0_hi, rho_lo)
    diff = max(abs(lo_c - lo_f), abs(hi_c - hi_f),
               abs(lo_c - lo_a), abs(hi_c - hi_a))
    return lo_c, hi_c, lo_f, hi_f, diff


def main():
    rows_out = []
    print('=' * 74)
    print('3a  gamma_min vs 总样本量 N（设计：5 剂量 × 2 个 That 水平，α 双侧）')
    print('=' * 74)
    print(f'{"N":>6} {"n/格":>5} {"SE(g)":>8} {"g_min@a=.05":>12} {"g_min@a=.0167":>14}')
    for N in (40, 60, 96, 120, 200, 300, 500, 800, 1200, 2000):
        g1, se1, nr = gamma_min(N, 0.05)
        g2, _, _ = gamma_min(N, 0.05 / 3)
        print(f'{N:>6} {nr:>5} {se1:>8.3f} {g1:>12.2f} {g2:>14.2f}')
        rows_out.append(('3a', N, 'gmin_a05', round(g1, 4), round(se1, 4)))
        rows_out.append(('3a', N, 'gmin_a0167', round(g2, 4), ''))

    print()
    print('=' * 74)
    print('3a 反解：检出指定 gamma 所需的总样本量')
    print('=' * 74)
    for target in (1.0, 0.8, 0.6, 0.5, 0.4, 0.3):
        lo, hi = 20, 20000
        for _ in range(50):
            mid = (lo + hi) // 2
            g, _, _ = gamma_min(mid, 0.05)
            if g > target:
                lo = mid
            else:
                hi = mid
        print(f'  gamma = {target:.1f}  ->  N* ≈ {hi}')
        rows_out.append(('3a_nstar', hi, 'gamma_target', target, ''))

    print()
    print('=' * 74)
    print('3a 对比倍数对所需样本量的影响（target gamma = 0.5）')
    print('=' * 74)
    for label, th in (('2x', 0.5), ('4x', 1.0), ('8x', 1.5)):
        lo, hi = 20, 20000
        for _ in range(50):
            mid = (lo + hi) // 2
            g, _, _ = gamma_min(mid, 0.05, t_half=th)
            if g > 0.5:
                lo = mid
            else:
                hi = mid
        print('  %s contrast in T-hat  ->  N* ~ %d' % (label, hi))
        rows_out.append(('3a_contrast', hi, 'contrast_%s' % label, 0.5, ''))

    print()
    print('=' * 74)
    print('3b  theta* = f0*R_ceil(rho) 的部分识别')
    print('=' * 74)
    band = theta_star_band(0.05, 0.45, [0.0, 0.1, 0.2, 0.3, 0.5])
    for rho in (0.0, 0.3, 0.5):
        pts = band[rho]
        vals = [v for _, v in pts]
        print(f'  rho={rho:.1f}: theta* 从 {vals[0]:.3f} (f0=0.05) 到 {vals[-1]:.3f} (f0=0.45)')
    allv = [v for rho in band for _, v in band[rho]]
    print(f'  全部可行域: theta* in [{min(allv):.3f}, {max(allv):.3f}]')
    for rho, pts in band.items():
        for f0, ts in pts:
            rows_out.append(('3b', round(f0, 4), f'rho{rho}', round(ts, 4), ''))

    print()
    print()
    print('=' * 74)
    print('3b 附：网格密度对 theta* 极值的影响（验证 M5 的网格一致性疑虑）')
    print('=' * 74)
    lo_c, hi_c, lo_f, hi_f, diff = grid_convergence()
    print(f'  61 x 5   : [{lo_c:.10f}, {hi_c:.10f}]')
    print(f'  201 x 101: [{lo_f:.10f}, {hi_f:.10f}]')
    print(f'  解析角点 : [{theta_star(0.05, 0.5):.10f}, {theta_star(0.45, 0.0):.10f}]')
    print(f'  最大绝对差: {diff:.2e}  ->  {"网格无关（极值在角点）" if diff < 1e-12 else "存在网格依赖，需检查"}')
    rows_out.append(('3b_conv', 0, 'lo_coarse', round(lo_c, 10), ''))
    rows_out.append(('3b_conv', 0, 'lo_fine', round(lo_f, 10), ''))
    rows_out.append(('3b_conv', 0, 'max_diff', diff, ''))

    print()
    print('=' * 74)
    print('3c  分歧集比例 vs f0（theta=0.5, rho=0.3）')
    print('=' * 74)
    That = load_that()
    print(f'  That 经验分布 n={len(That)} 中位={sorted(That)[len(That)//2]:.3f}x '
          f'范围={min(That):.2f}-{max(That):.2f}x')
    print(f'{"f0":>6} {"A_F":>7} {"1/A_F":>7} {"分歧%":>7}')
    best = (0, None)
    for k in range(0, 41):
        f0 = 0.05 + (0.45 - 0.05) * k / 40
        d, a = discordance(f0, 0.3, 0.5, That)
        if d > best[0]:
            best = (d, f0)
        if k % 4 == 0 or 0.18 <= f0 <= 0.26:
            print(f'{f0*100:>5.1f}% {a:>7.3f} {(1/a if a>0 else 0):>7.2f} {d*100:>6.1f}%')
        rows_out.append(('3c', round(f0, 4), 'discord', round(d, 4), round(a, 4)))
    print(f'  峰值: {best[0]*100:.1f}% at f0={best[1]*100:.1f}%')

    # ===== 作图用细网格 =====
    curves = []
    # 3a：N 对数网格
    import math as _m
    for k in range(161):
        N = 30 * (2500 / 30) ** (k / 160)
        Ni = int(round(N))
        g1, se1, _ = gamma_min(Ni, 0.05)
        g2, _, _ = gamma_min(Ni, 0.05 / 3)
        curves.append(('3a', Ni, 'a05', round(g1, 4), round(se1, 4)))
        curves.append(('3a', Ni, 'a0167', round(g2, 4), ''))
    # 3c：f0 细网格（0.5 pp）
    for k in range(801):
        f0 = 0.05 + 0.40 * k / 800
        d, a = discordance(f0, 0.3, 0.5, That)
        curves.append(('3c', round(f0, 5), 'discord', round(d * 100, 3), round(a, 5)))

    out2 = _p('fig3_curves.csv')
    with open(out2, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh)
        w.writerow(['panel', 'x', 'series', 'y', 'extra'])
        w.writerows(curves)
    print(f'写出 {out2}（{len(curves)} 行）')

    out = _p('fig3_data.csv')
    with open(out, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh)
        w.writerow(['panel', 'x', 'series', 'y', 'extra'])
        w.writerows(rows_out)
    print(f'\n写出 {out}（{len(rows_out)} 行）')


if __name__ == '__main__':
    main()
