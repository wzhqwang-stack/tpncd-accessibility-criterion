# tpncd-accessibility-criterion

Code and data accompanying the manuscript:

> **An accessibility criterion for palmitoylation-gated death, and why existing proteomics cannot test it**
> Zhiqiang Wang, Department of General Surgery, Tongren Hospital, Shanghai Jiao Tong University School of Medicine

The paper asks whether a tumour can be pushed across a palmitoylation-dependent death threshold, and shows that the question cannot be answered with currently available proteomics. It formalises the switch as a steady-state write–erase system with a dimensionless accessibility index, demonstrates that two readings of the threshold give opposite verdicts on the same tumour, and quantifies the four measurements that would separate them.

This repository contains everything needed to recompute every headline number and to regenerate every data panel in Figures 1–3.

---

## Quick check (no network required)

```
python verify_manuscript.py
```

Expected: the output ends with `PASS  — all headline numbers reproduced` and the exit code is 0. The script recomputes the headline numbers from the included data tables:

| Quantity | Recomputed | Paper |
|---|---|---|
| Pearson r (TECR protein vs mRNA) | 0.0495 | 0.050 |
| Paired samples | 96 | 96 |
| SD of TECR protein (log₂) | 0.3178 | 0.318 |
| Tumours with a protein value | 97 | 97 |
| Median (× cohort median) | 1.0935 | 1.09 |
| IQR (× cohort median) | 0.978–1.244 | 0.98–1.24 |
| Full range (× cohort median) | 0.529–2.071 | 0.53–2.07 |
| η² (MSI) | 0.0454 | 0.045 |
| MSS / MSI-H | 73 / 22 | 73 / 22 |
| f₀\* at ρ = 0.3, θ = 0.4 / 0.5 / 0.6 | 16.7 / 23.1 / 31.0 % | 16.7 / 23.1 / 31.0 % |
| γ_min at N = 96, α = 0.05 / 0.0167 | 2.096 / 2.536 | 2.10 / 2.54 |
| Discordance peak | 49.5 % | 49.5 % |
| N\* for γ = 0.5 at 2× / 4× / 8× contrast | 1,426 / 375 / 175 | 1,426 / 375 / 175 |

Only the Python standard library is required for `verify_manuscript.py` and for the compute scripts.

---

## Contents

```
.
├── verify_manuscript.py               # recomputes the headline numbers, prints PASS/FAIL
├── data/
│   ├── fig1_data.csv                  # curves of Fig. 1b–d (panel, x, series, y, extra)
│   ├── fig2_data.csv                  # per-tumour values behind Fig. 2 (sampleId, TECR, ...)
│   ├── fig3_data.csv                  # Fig. 3 panels
│   ├── fig3_curves.csv                # Fig. 3a/3b curves
│   └── second_cohort_TECR_paired.csv  # TCGA PanCancer Atlas TECR (second-cohort robustness)
└── code/
    ├── compute_fig1_criterion.py      # -> fig1_data.csv
    ├── compute_fig3_limits.py         # -> fig3_curves.csv, fig3_data.csv
    ├── fetch_fig2_data.py             # pulls CPTAC-2 from cBioPortal -> fig2_data.csv
    ├── compute_second_cohort.py       # second-cohort robustness
    ├── draw_fig1_criterion.py
    ├── draw_fig2_barriers.py
    ├── draw_fig3_limits.py
    ├── draw_fig4_assays.py            # schematic; contains no measured values
    ├── sensitivity_gamma.py
    └── sensitivity_domain.py
```

**Path handling.** Every script looks for its input CSV first beside itself, then in `../data/`, then in `../`, so the repository can be used as distributed. Outputs are written next to the script.

---

## Regenerating the figures

**Requirements:** Python 3.8 or later, and **Pillow (PIL)** for the plotting scripts. Nothing else: the compute scripts and `verify_manuscript.py` use the standard library only. `sensitivity_gamma.py` and `sensitivity_domain.py` import `compute_fig3_limits.py`, so keep the folder structure as distributed.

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

**Contrast dependence.** `compute_fig3_limits.py` repeats the power calculation for 2-, 4- and 8-fold contrasts in T̂ (0.5, 1.0 and 1.5 on the log₂ scale) and writes the three requirements to `data/fig3_data.csv` as panel `3a_contrast`; these are the three numbers quoted in the Fig. 3a legend.

**Note on units.** `fig2_data.csv` stores cross-sample-centred log₂ values. The paper reports abundance as a multiple of the cohort median, so medians and quantiles above are `2**` of the stored values. The SD is reported in log₂ units and is used as stored.

---

## Data sources

| Source | Used for | Access |
|---|---|---|
| cBioPortal study `coad_cptac_2019` (Vasaikar et al., 2019) | TECR protein and mRNA, MSI status; all of Fig. 2 | public, fetched at run time |
| cBioPortal study `coadread_tcga_pan_can_atlas_2018` (CPTAC proteomics, Wu et al., 2019) | second-cohort TECR mRNA–protein robustness | public; paired table included as `data/second_cohort_TECR_paired.csv` |
| Analytic forms in the paper's Methods | Fig. 1, Fig. 3 | no data needed |

The organoid statements in the Results come from already-published datasets (Herranz-Ors et al., 2026; Papaccio et al., 2023) and require no recomputation here; both are cited in the manuscript's reference list.

**Second-cohort robustness.** `code/compute_second_cohort.py` recomputes the TECR mRNA–protein association in the independent TCGA PanCancer Atlas sample set from `data/second_cohort_TECR_paired.csv` (Pearson r = 0.36, 95% CI 0.16–0.54; Spearman ρ = 0.38; n = 82 after excluding one not-detected protein value). It uses the standard library only and prints `SECOND_COHORT: PASS`.

---

## Scope

This repository supports a measurement-identifiability analysis. It does not contain new experimental data, and Figure 4 is a design schematic rather than a dataset. Every number reported in Figures 1–3 is reproducible from the files above.

## License

MIT — see [LICENSE](LICENSE).

## Citation

Citation details will be updated when the manuscript is published. Until then, please cite this repository by URL.
