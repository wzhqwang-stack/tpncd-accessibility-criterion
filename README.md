# Additional file 1

**Format:** ZIP archive containing Python scripts (.py) and comma-separated data tables (.csv), plus a verification script.

**Manuscript:** An accessibility criterion for palmitoylation-gated death, and why existing proteomics cannot test it

This additional file contains everything needed to regenerate every panel in Figures 1–3, reproduce Table 1, and recompute every statistic reported in the text, including a second-cohort robustness check.

---

## Contents

```
Additional file 1/
├── verify_manuscript.py        # checks the headline numbers and calls the two self-tests, prints PASS/FAIL
├── data/
│   ├── fig1_data.csv           # curves of Fig. 1b–d (panel, x, series, y, extra)
│   ├── fig2_data.csv           # per-tumour values behind Fig. 2 (sampleId, TECR, ...)
│   ├── fig3_data.csv           # Fig. 3 panels
│   ├── fig3_curves.csv         # Fig. 3a/3b curves
│   ├── table1_theta_range.csv  # Table 1 (theta* range for four lower bounds on rho)
│   └── second_cohort_TECR_paired.csv  # TCGA PanCancer Atlas TECR (§3.3 robustness)
└── code/
    ├── compute_fig1_criterion.py   # -> fig1_data.csv
    ├── compute_fig3_limits.py      # -> fig3_curves.csv, fig3_data.csv
    ├── compute_table1.py           # -> table1_theta_range.csv (Table 1)
    ├── fetch_fig2_data.py          # pulls CPTAC-2 from cBioPortal -> fig2_data.csv
    ├── compute_stats_fig2.py       # Welch t/df/p, pooled F, eta2, omega2, Fisher CI, Spearman
    ├── draw_fig1_criterion.py
    ├── draw_fig2_barriers.py
    ├── draw_fig3_limits.py
    ├── draw_fig4_assays.py         # schematic; contains no measured values
    ├── sensitivity_gamma.py        # Methods 2.5
    ├── sensitivity_domain.py       # Methods 2.5
    └── compute_second_cohort.py    # §3.3 second-cohort robustness
```

---

## Quick check (no network required)

```
cd <unzipped folder>
python verify_manuscript.py
```

Expected output ends with `PASS — all headline numbers reproduced` and exit code 0. The script also runs `code/compute_stats_fig2.py` and `code/compute_table1.py`, whose own `PASS` lines cover the Welch test, the Fisher interval for r, the Spearman correlation, and every entry of Table 1. It re-derives from `data/fig2_data.csv`:

| Quantity | Recomputed | Paper |
|---|---|---|
| Pearson r (TECR protein vs mRNA) | 0.0495 | 0.050 |
| Paired samples | 96 | 96 |
| SD of TECR protein (log₂) | 0.3178 | 0.318 |
| Tumours with a protein value | 97 | 97 |
| Median (fold scale, matrix as distributed) | 1.0935 | 1.09 |
| IQR (fold scale, matrix as distributed) | 0.978–1.244 | 0.98–1.24 |
| Full range (fold scale, matrix as distributed) | 0.529–2.071 | 0.53–2.07 |
| η² (MSI) | 0.0454 | 0.045 |
| MSS / MSI-H | 73 / 22 | 73 / 22 |
| f₀\* at ρ=0.3, θ=0.4/0.5/0.6 | 16.7 / 23.1 / 31.0% | 16.7 / 23.1 / 31.0% |
| γ_min at N=96, α=0.05 / 0.0167 | 2.096 / 2.536 | 2.10 / 2.54 |
| Discordance peak | 49.5% | 49% |
| N\* for γ=0.5 at 2× / 4× / 8× contrast | 1,426 / 375 / 175 | 1,426 / 375 / 175 |
| Welch t, df, p (MSS vs MSI-H) | 1.929, 30.76, 0.063 | 1.93, 30.8, 0.063 |
| pooled F(1,93), η², ω² | 4.422, 0.0454, 0.0348 | 4.4, 0.045, 0.035 |
| 95% CI for r (Fisher) | −0.152 to 0.248 | −0.15 to 0.25 |
| Spearman ρ | 0.0944 | 0.094 |
| Table 1: θ\* min / max / span at ρ ≥ 0.01 | 0.0952 / 0.9879 / 10.37× | 0.095 / 0.988 / 10.4× |

**Path handling.** Every script looks for its input CSV first beside itself, then in `../data/`, then in `../`, so the folder structure can be used as distributed. Outputs are written next to the script.

**Contrast dependence.** `compute_fig3_limits.py` repeats the power calculation for 2-, 4- and 8-fold contrasts in T̂ (`t_half` = 0.5, 1.0, 1.5 on the log₂ scale) and writes the three requirements to `data/fig3_data.csv` as panel `3a_contrast`; these are the three numbers quoted in the Fig. 3a legend.

**Note on units.** `fig2_data.csv` stores cross-sample-centred log₂ values. The paper reports Section 3.3 abundance on the fold scale of the matrix as distributed (reference channel = unity), so medians and quantiles above are `2**` of the stored values; Section 3.4 divides T-hat by the cohort median (1.09) before the identifiability calculations. The SD is reported in log₂ units and is used as stored.

---

## Regenerating the figures

**Requirements:** Python 3.8 or later, and **Pillow (PIL)** for the plotting scripts. Nothing else is needed: the compute scripts and `verify_manuscript.py` use the Python standard library only. `sensitivity_gamma.py` and `sensitivity_domain.py` import `compute_fig3_limits.py`, so keep the folder structure as distributed.

```
cd code
python compute_fig1_criterion.py     # writes fig1_data.csv
python draw_fig1_criterion.py        # writes Fig1 (needs Pillow)
python fetch_fig2_data.py            # needs network: cBioPortal coad_cptac_2019
python draw_fig2_barriers.py         # writes Fig2 (needs Pillow)
python compute_fig3_limits.py        # writes fig3_curves.csv, fig3_data.csv
python draw_fig3_limits.py           # writes Fig3 (needs Pillow)
python draw_fig4_assays.py           # writes Fig4, schematic (needs Pillow)
```

No step uses random number generation, so no seed is required and the outputs are reproducible. Figure 4 deliberately contains no measured values.

## Data sources

| Source | Used for | Access |
|---|---|---|
| cBioPortal study `coad_cptac_2019` (Vasaikar et al., 2019) | protein and mRNA of TECR, MSI status; all of Fig. 2 | public, fetched at run time |
| cBioPortal study `coadread_tcga_pan_can_atlas_2018` (CPTAC proteomics, Wu et al., 2019) | second-cohort TECR mRNA–protein robustness (§3.3) | public; paired table included as `second_cohort_TECR_paired.csv` |
| Analytic forms in Methods 2.1–2.4 | Fig. 1, Fig. 3 | no data needed |

The organoid statements in Results 3.3 come from already-published datasets (Herranz-Ors et al., 2026; Papaccio et al., 2023) and require no recomputation here; both are cited in the reference list.

**Second-cohort robustness (§3.3).** `code/compute_second_cohort.py` recomputes the TECR mRNA–protein association in the independent TCGA PanCancer Atlas sample set from `data/second_cohort_TECR_paired.csv` (Pearson r = 0.36, 95% CI 0.16–0.54; Spearman ρ = 0.38; n = 82 after excluding one not-detected protein value). It uses the standard library only and prints `SECOND_COHORT: PASS`.
