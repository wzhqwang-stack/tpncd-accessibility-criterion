#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""compute_second_cohort.py — 第二样本集（TCGA PanCancer Atlas）TECR mRNA-蛋白稳健性复核。

复现稿件 §3.3 的第二样本集结果：Pearson r=0.36 (95%CI 0.16-0.54)、Spearman rho=0.38。
数据：data/second_cohort_TECR_paired.csv（cBioPortal coadread_tcga_pan_can_atlas_2018，
     protein_quantification + rna_seq_v2_mrna，TECR entrez=9524，2026-12-01 拉取）。
口径：mRNA 已 log2；蛋白=0 为未检出（删失），按缺失剔除（主分析 n=82）。
只依赖标准库。运行：python code/compute_second_cohort.py
"""
import csv, math, os, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data', 'second_cohort_TECR_paired.csv')


def pearson(x, y):
    n = len(x); mx = sum(x)/n; my = sum(y)/n
    sxy = sum((a-mx)*(b-my) for a, b in zip(x, y))
    sxx = sum((a-mx)**2 for a in x); syy = sum((b-my)**2 for b in y)
    return sxy/math.sqrt(sxx*syy)


def spearman(x, y):
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0]*len(v); i = 0
        while i < len(order):
            j = i
            while j+1 < len(order) and v[order[j+1]] == v[order[i]]:
                j += 1
            for k in range(i, j+1):
                r[order[k]] = (i+j)/2 + 1
            i = j+1
        return r
    return pearson(rank(x), rank(y))


def fisher_ci(r, n):
    z = 0.5*math.log((1+r)/(1-r)); se = 1/math.sqrt(n-3); zc = 1.959964
    lo, hi = z-zc*se, z+zc*se
    return (math.exp(2*lo)-1)/(math.exp(2*lo)+1), (math.exp(2*hi)-1)/(math.exp(2*hi)+1)


def main():
    rows = list(csv.DictReader(open(DATA, encoding='utf-8-sig')))
    det = [r for r in rows if int(r['protein_detected']) == 1]
    px = [float(r['TECR_protein_log2']) for r in det]
    py = [float(r['TECR_mrna_log2']) for r in det]
    n = len(px)
    r = pearson(px, py); rho = spearman(px, py); lo, hi = fisher_ci(r, n)
    sd = statistics.stdev(px)
    print('第二样本集 (TCGA PanCancer Atlas)  n=%d (剔 %d 未检出)' % (n, len(rows)-n))
    print('  Pearson r=%.4f  95%%CI [%.3f, %.3f]' % (r, lo, hi))
    print('  Spearman rho=%.4f' % rho)
    print('  蛋白 SD(log2)=%.4f' % sd)
    ok = abs(r-0.3626) < 0.005 and abs(rho-0.3798) < 0.005 and n == 82
    print('SECOND_COHORT:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
