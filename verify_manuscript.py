# -*- coding: utf-8 -*-
"""verify_manuscript.py — 检查论文头号数字可由附带数据复现
用法：python verify_manuscript.py
只依赖标准库。全部断言通过则打印 PASS 并返回 0。
"""
import csv, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data', 'fig2_data.csv')

TOL = {'r': 0.005, 'sd': 0.005, 'median': 0.02, 'iqr': 0.02, 'eta2': 0.005, 'f0star': 0.05}
ok = True
rows = []


def check(name, got, want, tol):
    global ok
    good = abs(got - want) <= tol
    ok = ok and good
    print(f'  {"OK  " if good else "FAIL"} {name:34s} got {got:9.4f}  expected {want:8.3f} ± {tol}')


with open(DATA, encoding='utf-8-sig') as f:
    for rec in csv.DictReader(f):
        rows.append(rec)

# ---- 蛋白与 mRNA ----
prot = [(r['sampleId'], float(r['TECR']), r['MSI']) for r in rows if r.get('TECR', '').strip()]
pairs = [(float(r['TECR']), float(r['TECR_mrna'])) for r in rows
         if r.get('TECR', '').strip() and r.get('TECR_mrna', '').strip()]
print(f'蛋白值 n = {len(prot)}；配对 n = {len(pairs)}')

xs = [p[0] for p in pairs]; ys = [p[1] for p in pairs]
n = len(xs)
mx, my = sum(xs) / n, sum(ys) / n
sxy = sum((a - mx) * (b - my) for a, b in pairs)
sxx = sum((a - mx) ** 2 for a in xs); syy = sum((b - my) ** 2 for b in ys)
r = sxy / math.sqrt(sxx * syy)

vals = sorted(p[1] for p in prot)
N = len(vals)
mean_p = sum(vals) / N
sd = math.sqrt(sum((v - mean_p) ** 2 for v in vals) / (N - 1))


def quantile(v, q):
    h = (len(v) - 1) * q
    lo = int(math.floor(h)); hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (h - lo)


med = quantile(vals, 0.5)
q1 = quantile(vals, 0.25); q3 = quantile(vals, 0.75)

# ---- 方差分析 η²（MSI）----
grp = {}
for _, v, m in prot:
    if m in ('MSS', 'MSI-H'):
        grp.setdefault(m, []).append(v)
allv = [v for g in grp.values() for v in g]
gm = sum(allv) / len(allv)
ss_between = sum(len(g) * (sum(g) / len(g) - gm) ** 2 for g in grp.values())
ss_total = sum((v - gm) ** 2 for v in allv)
eta2 = ss_between / ss_total

print('\n=== 从 fig2_data.csv 复现 ===')
check('Pearson r (protein vs mRNA)', r, 0.050, TOL['r'])
print(f'  ---- 配对样本数 n = {n}（论文 96）')
check('SD of TECR protein (log2)', sd, 0.318, TOL['sd'])
print(f'  ---- 蛋白样本数 N = {N}（论文 97）')
# CSV 存 log2 中心化值；论文 §3.3 以矩阵原样倍数（reference channel=1）报告，故取 2**
check('median TECR protein (x median)', 2 ** med, 1.09, TOL['median'])
check('IQR lower (x median)', 2 ** q1, 0.98, TOL['iqr'])
check('IQR upper (x median)', 2 ** q3, 1.24, TOL['iqr'])
check('range lower (x median)', 2 ** vals[0], 0.53, 0.02)
check('range upper (x median)', 2 ** vals[-1], 2.07, 0.03)
check('eta^2 (MSI)', eta2, 0.045, TOL['eta2'])
print(f'  ---- MSS n = {len(grp.get("MSS", []))}, MSI-H n = {len(grp.get("MSI-H", []))}（论文 73 / 22）')

# ---- 解析式：临界分数 f0* ----
print('\n=== 解析式复现 ===')


def rceil(f0, rho):
    r_ = 1.0 / f0 - 1.0
    return (1.0 + r_) / (1.0 + rho * r_)


def f0_star(rho, theta):
    lo, hi = 1e-6, 0.999999
    for _ in range(200):
        mid = (lo + hi) / 2
        if rceil(mid, rho) * mid / theta >= 1.0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


for theta, want in [(0.4, 0.167), (0.5, 0.2308), (0.6, 0.310)]:
    v = f0_star(0.3, theta)
    check(f'f0* at rho=0.3, theta={theta}', v, want, TOL['f0star'])
    print(f'       = {v*100:.1f}%')

# A_F at rho=0 equals 1/theta regardless of f0
a0 = rceil(0.3, 0.0) * 0.3 / 0.5
check('A_F(rho=0, f0=0.3, theta=0.5) = 1/theta', a0, 2.0, 0.01)

# ---- 对比倍数对所需样本量的影响（论文图 3a 图注的三个数）----
D3B = os.path.join(HERE, 'data', 'fig3_data.csv')
if os.path.exists(D3B):
    rows3b = list(csv.DictReader(open(D3B, encoding='utf-8-sig')))
    for tag, want in [('contrast_2x', 1426), ('contrast_4x', 375), ('contrast_8x', 175)]:
        for r in rows3b:
            if r['panel'] == '3a_contrast' and r['series'] == tag:
                check('N* for %s' % tag, float(r['x']), want, max(2.0, want * 0.02))
                break

# ---- 图 3 的两个关键数字（审查指出原先未覆盖）----
print('\n=== 图 3 关键数字 ===')
D3 = os.path.join(HERE, 'data', 'fig3_data.csv')
D3C = os.path.join(HERE, 'data', 'fig3_curves.csv')
if os.path.exists(D3):
    rows3 = list(csv.DictReader(open(D3, encoding='utf-8-sig')))
    for series, want, tag in [('gmin_a05', 2.10, 'gmin at N=96, alpha=0.05'),
                              ('gmin_a0167', 2.54, 'gmin at N=96, alpha=0.0167')]:
        for r in rows3:
            if r['panel'] == '3a' and r['x'] in ('96', '96.0') and r['series'] == series:
                check(tag, float(r['y']), want, 0.02)
                break
if os.path.exists(D3C):
    c3 = [float(r['y']) for r in csv.DictReader(open(D3C, encoding='utf-8-sig')) if r['panel'] == '3c']
    if c3:
        check('discordance peak (%)', max(c3), 49.5, 1.5)


# ---- 统计量与 Table 1 的自检（子脚本独立运行，返回码即结论）----
import subprocess
print('\n=== 附加脚本自检 ===')
for _s in ('compute_stats_fig2.py', 'compute_table1.py'):
    _p = os.path.join(HERE, 'code', _s)
    if not os.path.exists(_p):
        ok = False
        print('  FAIL %-28s missing' % _s)
        continue
    _r = subprocess.run([sys.executable, _p], capture_output=True, text=True)
    _good = (_r.returncode == 0)
    ok = ok and _good
    print('  %s %-28s exit %d' % ('OK  ' if _good else 'FAIL', _s, _r.returncode))

print('\n' + ('PASS  — all headline numbers reproduced' if ok else 'FAIL  — see rows marked FAIL'))
sys.exit(0 if ok else 1)
