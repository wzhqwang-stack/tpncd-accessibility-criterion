# -*- coding: utf-8 -*-
"""Fig 1 的计算：判据的几何

1b  A_F(f0, rho) 的四档分区（theta = 0.5）
1c  临界 f0*(rho)：A_F = 1 的等值线，theta = 0.4/0.5/0.6
1d  (f0, That) 相图：两口径的三区划分

输出 fig1_data.csv。纯标准库。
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

def r_ceil(f0, rho):
    r = 1.0 / f0 - 1.0
    return (1.0 + r) / (1.0 + rho * r)


def A_f(f0, rho, th=0.5):
    return f0 * r_ceil(f0, rho) / th


def f0_star(rho, th, lo=0.005, hi=0.999):
    for _ in range(200):
        mid = (lo + hi) / 2
        if A_f(mid, rho, th) < 1.0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def main():
    rows = []

    # 1b：A_F vs f0 的曲线族（固定 rho）
    f0s = [0.02 + 0.46 * k / 200 for k in range(201)]
    for rho in (0.0, 0.05, 0.1, 0.2, 0.3, 0.5):
        for f0 in f0s:
            rows.append(('1b', round(f0, 5), f'rho{rho:g}', round(A_f(f0, rho, 0.5), 5), ''))
    print('1b 曲线族', len(f0s), '点 x 6 条')
    for f0 in (0.05, 0.1, 0.15, 0.231, 0.3, 0.4):
        line = '  f0={:.3f}: '.format(f0)
        for rho in (0.0, 0.2, 0.4, 0.6):
            line += f'rho{rho:g}={A_f(f0, rho, 0.5):.2f}  '
        print(line)

    # 1c：临界 f0*(rho)
    for th in (0.4, 0.5, 0.6):
        for k in range(61):
            rho = 0.60 * k / 60
            rows.append(('1c', round(rho, 4), f'th{th:g}', round(f0_star(rho, th), 5), ''))
    print('\n1c 临界 f0:')
    for th in (0.4, 0.5, 0.6):
        print(f'  theta={th}: rho=0 -> {f0_star(0, th)*100:.1f}%,  '
              f'rho=0.3 -> {f0_star(0.3, th)*100:.1f}%,  '
              f'rho=0.6 -> {f0_star(0.6, th)*100:.1f}%')

    # 1d：相图边界 That = 1/A_F(f0)
    for k in range(121):
        f0 = 0.05 + 0.40 * k / 120
        a = A_f(f0, 0.3, 0.5)
        rows.append(('1d', round(f0, 4), 'That_boundary', round(1.0 / a, 5), round(a, 5)))
    print(f'\n1d 边界: f0=5% -> That={1/A_f(0.05,0.3,0.5):.2f};  '
          f'f0={f0_star(0.3,0.5)*100:.1f}% -> That=1.00')
    print(f'1d 临界 f0* = {f0_star(0.3,0.5)*100:.2f}%')

    out = _p('fig1_data.csv')
    with open(out, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh)
        w.writerow(['panel', 'x', 'series', 'y', 'extra'])
        w.writerows(rows)
    print(f'\n写出 {out}（{len(rows)} 行）')


if __name__ == '__main__':
    main()
