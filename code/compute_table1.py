# -*- coding: utf-8 -*-
"""compute_table1.py -- regenerate Table 1 (range of theta* for four lower bounds on rho)

Table 1 in the manuscript (Methods 2.4.2). The range is taken over the JOINT domain
    f0 in [0.05, 0.45]  x  rho in [rho_lower, 0.5]
because theta* is monotone decreasing in rho: the minimum is attained at the upper
end of rho (0.5) and the maximum at the stated lower bound.

  theta* = f0 * R_ceil(rho),  R_ceil(rho) = (1+r)/(1+rho*r),  r = 1/f0 - 1

Manuscript values:
  0.01 | 0.095 - 0.988 | 10.4x
  0.05 | 0.095 - 0.942 |  9.9x
  0.10 | 0.095 - 0.891 |  9.4x
  0.30 | 0.095 - 0.732 |  7.7x

Standard library only. Prints PASS/FAIL, returns 0 on success.
"""
import csv, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'data', 'table1_theta_range.csv')
F0 = [0.05 + 0.40 * k / 60.0 for k in range(61)]     # 61 points on [0.05, 0.45]
RHO_UPPER = 0.5                                      # upper end of the rho domain
ok = True


def theta_star(f0, rho):
    r = 1.0 / f0 - 1.0
    return f0 * (1.0 + r) / (1.0 + rho * r)


def check(name, got, want, tol):
    global ok
    good = abs(got - want) <= tol
    ok = ok and good
    print('  %s %-24s got %8.4f  expected %8.3f +- %s' % ('OK  ' if good else 'FAIL', name, got, want, tol))


print('theta* = f0 * (1+r)/(1+rho*r),  r = 1/f0 - 1')
print('domain: f0 in [0.05, 0.45] (%d points)  x  rho in [lower, %.1f]' % (len(F0), RHO_UPPER))
print()
print('%-10s %-18s %-8s' % ('rho_lower', 'theta* range', 'span'))
rows_out = []
for lo_rho in (0.01, 0.05, 0.10, 0.30):
    # theta* decreases in rho, so extremes sit at the two ends of the rho interval
    vals = []
    for f in F0:
        for rho in (lo_rho, RHO_UPPER):
            vals.append(theta_star(f, rho))
    lo, hi = min(vals), max(vals)
    span = hi / lo
    rows_out.append((lo_rho, lo, hi, span))
    print('%-10.2f %-18s %-8.1fx' % (lo_rho, '%.3f - %.3f' % (lo, hi), span))

with open(OUT, 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh)
    w.writerow(['rho_lower', 'rho_upper', 'theta_min', 'theta_max', 'span'])
    for lo_rho, lo, hi, span in rows_out:
        w.writerow(['%.2f' % lo_rho, '%.2f' % RHO_UPPER, '%.4f' % lo, '%.4f' % hi, '%.2f' % span])
print('\nwritten: %s' % os.path.abspath(OUT))

print('\n=== compare with Table 1 in the manuscript ===')
expect = {0.01: (0.095, 0.988, 10.4), 0.05: (0.095, 0.942, 9.9),
          0.10: (0.095, 0.891, 9.4), 0.30: (0.095, 0.732, 7.7)}
for lo_rho, lo, hi, span in rows_out:
    e = expect[lo_rho]
    check('rho>=%.2f theta_min' % lo_rho, lo, e[0], 0.001)
    check('rho>=%.2f theta_max' % lo_rho, hi, e[1], 0.001)
    check('rho>=%.2f span' % lo_rho, span, e[2], 0.1)

print('\n' + ('PASS  -- Table 1 reproduced' if ok else 'FAIL  -- see rows marked FAIL'))
sys.exit(0 if ok else 1)
