# -*- coding: utf-8 -*-
"""gamma_min 对设计假设的敏感性：beta0、beta_d、剂量水平数、T̂ 倍数

方法节需要交代这些假设的影响幅度。复用 compute_fig3_limits 的 Fisher 信息内核。
"""
import math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compute_fig3_limits import inv4, expit, norm_ppf


def se_gamma(pts, gamma, b0, bd, bt):
    info = [[0.0] * 4 for _ in range(4)]
    for xd, xt in pts:
        p = expit(b0 + bd * xd + bt * xt + gamma * xd * xt)
        w = p * (1 - p)
        x = (1.0, xd, xt, xd * xt)
        for i in range(4):
            for j in range(4):
                info[i][j] += w * x[i] * x[j]
    return math.sqrt(inv4(info)[3][3])


def gmin(N, alpha, b0, bd, bt, doses, thalf):
    n_rep = max(1, int(round(N / (len(doses) * 2))))
    pts = [(xd, xt) for xd in doses for xt in (-thalf, thalf) for _ in range(n_rep)]
    za = norm_ppf(1 - alpha / 2)
    lo, hi = 1e-4, 8.0
    for _ in range(60):
        mid = (lo + hi) / 2
        z = mid / se_gamma(pts, mid, b0, bd, bt) - za
        if 0.5 * (1 + math.erf(z / math.sqrt(2))) < 0.80:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


D5 = [-1.0, -0.5, 0.0, 0.5, 1.0]
print('=' * 70)
print('gamma_min 的敏感性（默认 beta0=-0.5, beta_d=1.2, 5 剂量, T 1x/2x, alpha=0.05）')
print('=' * 70)
base96 = gmin(96, 0.05, -0.5, 1.2, 0.0, D5, 0.5)
base1400 = gmin(1400, 0.05, -0.5, 1.2, 0.0, D5, 0.5)
print(f'基准: N=96 -> {base96:.2f};  N=1400 -> {base1400:.2f}')

print('\n-- 基线死亡率 beta0 --')
for b0 in (-2.0, -1.0, -0.5, 0.0, 0.5):
    g96 = gmin(96, 0.05, b0, 1.2, 0.0, D5, 0.5)
    print(f'  beta0={b0:>5.1f}: N=96 -> {g96:.2f}  (相对基准 {g96/base96-1:+.0%})')

print('\n-- 剂量效应 beta_d --')
for bd in (0.6, 1.2, 2.0, 3.0):
    g96 = gmin(96, 0.05, -0.5, bd, 0.0, D5, 0.5)
    print(f'  beta_d={bd:>4.1f}: N=96 -> {g96:.2f}  (相对基准 {g96/base96-1:+.0%})')

print('\n-- 剂量水平数 --')
for k, doses in ((3, [-1.0, 0.0, 1.0]), (5, D5), (7, [-1.0, -0.667, -0.333, 0.0, 0.333, 0.667, 1.0])):
    g96 = gmin(96, 0.05, -0.5, 1.2, 0.0, doses, 0.5)
    print(f'  {k} 个剂量: N=96 -> {g96:.2f}  (相对基准 {g96/base96-1:+.0%})')

print('\n-- T̂ 主效应 beta_T（稿件 §2.5 需要，2026-12-13 补）--')
for bt in (-0.5, -0.25, 0.0, 0.25, 0.5):
    g96 = gmin(96, 0.05, -0.5, 1.2, bt, D5, 0.5)
    print(f'  beta_T={bt:>5.2f}: N=96 -> {g96:.2f}  (相对基准 {g96/base96-1:+.0%})')

print('\n-- T̂ 对比倍数（x_T = ±thalf，即 2^thalf 倍）--')
for mult, th in ((1.5, math.log2(1.5) / 2), (2.0, 0.5), (3.0, math.log2(3.0) / 2), (4.0, 1.0)):
    g96 = gmin(96, 0.05, -0.5, 1.2, 0.0, D5, th)
    print(f'  {mult:.1f} 倍: N=96 -> {g96:.2f}  (相对基准 {g96/base96-1:+.0%})')

print('\n' + '=' * 70)
print('结论：若各假设下相对基准变动都在 ±25% 以内，则"约 1,400 例"的量级结论稳健。')
