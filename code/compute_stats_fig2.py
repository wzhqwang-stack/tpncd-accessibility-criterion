# -*- coding: utf-8 -*-
"""compute_stats_fig2.py — 计算稿件 §3.3 的检验统计量，使每个报告值都有代码来源

稿件报告值（manuscript_v2.0_BMC，§3.3）：
  Welch t = 1.93, df = 30.8, p = 0.063       (MSS vs MSI-H, TECR protein)
  pooled F(1,93) = 4.4, p = 0.038, eta2 = 0.045
  Pearson r = 0.050 (n = 96), 95% CI -0.15 to 0.25, p = 0.63
  Spearman rho = 0.094 (n = 96)
  组均值 1.12 vs 1.00（矩阵原样尺度）, 方差比 1.38

只依赖标准库。运行：python compute_stats_fig2.py
全部断言通过则打印 PASS 并返回 0。
"""
import csv, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data', 'fig2_data.csv')

ok = True


def check(name, got, want, tol):
    global ok
    good = abs(got - want) <= tol
    ok = ok and good
    print('  %s %-32s got %9.4f  expected %8.3f +- %s' % ('OK  ' if good else 'FAIL', name, got, want, tol))


# ---------- 正则化不完全贝塔函数（Numerical Recipes betacf/betai）----------
def betacf(a, b, x):
    MAXIT, EPS, FPMIN = 200, 3.0e-12, 1.0e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < EPS:
            break
    return h


def betai(a, b, x):
    """正则化不完全贝塔函数 I_x(a,b)"""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * betacf(a, b, x) / a
    return 1.0 - bt * betacf(b, a, 1.0 - x) / b


def t_two_sided_p(t, df):
    return betai(0.5 * df, 0.5, df / (df + t * t))


# ---------- 读数据 ----------
rows = []
with open(DATA, encoding='utf-8-sig') as f:
    for rec in csv.DictReader(f):
        rows.append(rec)

mss = [float(r['TECR']) for r in rows if r.get('TECR', '').strip() and r.get('MSI') == 'MSS']
msih = [float(r['TECR']) for r in rows if r.get('TECR', '').strip() and r.get('MSI') == 'MSI-H']
print('MSS n = %d, MSI-H n = %d' % (len(mss), len(msih)))


def mean(v):
    return sum(v) / len(v)


def var(v):
    m = mean(v)
    return sum((x - m) ** 2 for x in v) / (len(v) - 1)


n1, n2 = len(mss), len(msih)
m1, m2 = mean(mss), mean(msih)
v1, v2 = var(mss), var(msih)

# ---------- Welch ----------
se = math.sqrt(v1 / n1 + v2 / n2)
t_welch = (m1 - m2) / se
df_welch = (v1 / n1 + v2 / n2) ** 2 / ((v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1))
p_welch = t_two_sided_p(t_welch, df_welch)

# ---------- pooled ANOVA ----------
allv = mss + msih
grand = mean(allv)
ssb = n1 * (m1 - grand) ** 2 + n2 * (m2 - grand) ** 2
ssw = (n1 - 1) * v1 + (n2 - 1) * v2
df_b, df_w = 1, n1 + n2 - 2
F = (ssb / df_b) / (ssw / df_w)
p_F = betai(0.5 * df_w, 0.5, df_w / (df_w + F))
eta2 = ssb / (ssb + ssw)
omega2 = (ssb - df_b * (ssw / df_w)) / (ssb + ssw + ssw / df_w)

# ---------- Pearson + Fisher CI ----------
pairs = [(float(r['TECR']), float(r['TECR_mrna'])) for r in rows
         if r.get('TECR', '').strip() and r.get('TECR_mrna', '').strip()]
xs = [p[0] for p in pairs]
ys = [p[1] for p in pairs]
n = len(xs)
mx, my = mean(xs), mean(ys)
sxy = sum((a - mx) * (b - my) for a, b in pairs)
sxx = sum((a - mx) ** 2 for a in xs)
syy = sum((b - my) ** 2 for b in ys)
r = sxy / math.sqrt(sxx * syy)
z = 0.5 * math.log((1 + r) / (1 - r))
sez = 1.0 / math.sqrt(n - 3)
lo = math.tanh(z - 1.959964 * sez)
hi = math.tanh(z + 1.959964 * sez)
t_r = r * math.sqrt((n - 2) / (1 - r * r))
p_r = t_two_sided_p(t_r, n - 2)


def rankify(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    ranks = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


rx, ry = rankify(xs), rankify(ys)
mrx, mry = mean(rx), mean(ry)
sxy_r = sum((a - mrx) * (b - mry) for a, b in zip(rx, ry))
sxx_r = sum((a - mrx) ** 2 for a in rx)
syy_r = sum((b - mry) ** 2 for b in ry)
spearman = sxy_r / math.sqrt(sxx_r * syy_r)

# ---------- 报告 ----------
print('\n=== Welch t (MSS vs MSI-H, TECR protein) ===')
print('  t = %.4f, df = %.2f, p = %.4f' % (t_welch, df_welch, p_welch))
print('=== Pooled one-way ANOVA ===')
print('  F(%d,%d) = %.3f, p = %.4f, eta2 = %.4f, omega2 = %.4f' % (df_b, df_w, F, p_F, eta2, omega2))
print('  variance ratio s2_MSI/s2_MSS = %.3f' % (v2 / v1))
print('  group means: MSS %.4f, MSI-H %.4f (fold %.3f vs %.3f)' % (m1, m2, 2 ** m1, 2 ** m2))
print('=== Pearson / Spearman (TECR protein vs mRNA) ===')
print('  r = %.4f (n = %d), 95%% CI %.3f to %.3f, p = %.3f' % (r, n, lo, hi, p_r))
print('  Spearman rho = %.4f' % spearman)

print('\n=== 与稿件报告值对照 ===')
check('Welch t', t_welch, 1.93, 0.01)
check('Welch df', df_welch, 30.8, 0.1)
check('Welch p', p_welch, 0.063, 0.003)
check('pooled F', F, 4.4, 0.05)
check('eta2', eta2, 0.045, 0.002)
check('omega2', omega2, 0.035, 0.002)
check('Pearson r', r, 0.050, 0.002)
check('CI lower', lo, -0.15, 0.005)
check('CI upper', hi, 0.25, 0.005)
check('Spearman rho', spearman, 0.094, 0.005)
check('MSS mean (fold)', 2 ** m1, 1.12, 0.005)
check('MSI-H mean (fold)', 2 ** m2, 1.00, 0.005)

print('\n' + ('PASS  — all statistics reproduced' if ok else 'FAIL  — see rows marked FAIL'))
sys.exit(0 if ok else 1)
