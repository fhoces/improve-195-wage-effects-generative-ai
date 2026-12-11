# Row 195: The Wage Effects of Generative AI (Azar, Gine and Sanz-Espin, August 21, 2026): code written from the paper

This folder rebuilds the OEWS part of the paper from public raw data. The pipeline:

1. Build the occupation by four-digit industry panel for May 2018 to May 2025.
2. Harmonize the codes as in Appendix B.
3. Attach exposure (Eloundou et al.) and a public work-from-home measure. The authors' Revelio measure is private, so a stand-in is used.
4. Build the inverse-probability weights of equation (3.2).
5. Estimate Table 3 and Table 10, columns (2) to (4).

The authors published no code or data. Every choice the paper leaves open is in `out/choices.tsv`. The file was hashed before the first wage regression; the hash is in `out/choices.sha256`.

## Scripts (run in this order, from this folder, with Python 3, pandas, numpy, openpyxl)

| Script | What it does | Writes |
|---|---|---|
| `code/00_convert.py <folder>` | Reads each `nat4d_MYYYY_dl.xlsx` once and saves it as text | `inputs/cache/nat4d_<year>.csv` |
| `code/01_panel.py <folder>` | Inventory of the files, SOC and NAICS maps, the panel under each pre-listed reading, gate G1 on the sample counts | `out/inventory.txt`, `out/soc_map.csv`, `out/naics_map.csv`, `out/g1_counts.csv`, `out/g1_drops.txt`, `inputs/panel_<reading>.csv` |
| `code/02_exposure.py <folder>` | Gate G2: exposure variants against the moments of Table 1 and Figure 1 | `out/g2_exposure.csv`, `out/g2_verdict.txt`, `inputs/exposure_chosen.csv` |
| `code/03_weights.py <folder>` | Work-from-home measures, weights under each reading of X, gate G3 on the P10 to P90 contrast | `inputs/cells.csv`, `out/g3_contrast.csv`, `out/g3_verdict.txt` |
| `code/04_estimate.py <folder>` | Table 3, Table 10, the variants and the verdict | `out/table3_ours.csv`, `out/table10_ours.csv`, `out/diagnostics.csv`, `out/checks.txt` |
| `test/test_all.py <folder>` | Tests on made-up inputs: planted effects, hand-built code maps | `test/RESULT.txt` (passed or failed only) |

The scripts import three helpers:
- `code/harmonize.py`: rule A1, and the NAICS rule at four digits.
- `code/weights.py`: kernel densities with Silverman's rule of thumb, the nonparametric and parametric weights, and a weighted percentile.
- `code/estimator.py`: two absorbed fixed effects by alternating weighted projections, with standard errors clustered as in Stata (CRV1).

The whole chain runs in about a minute after the conversion step, which takes about a minute.

## Switches

- **Sample reading.** `01_panel.py` builds every reading of the grid. The other scripts read `panel_N2_S1_T1_Y1.csv`; to use another reading, change that file name. The grid has four parts:
  - N1: Appendix B industries; N2: industries as coded;
  - S1: OES aggregate codes dropped; S2: kept;
  - T1: top-coded wages dropped; T2: kept at the top code;
  - Y1 and Y2: the order of lookup in the hybrid SOC years.
- **Exposure, weights and work-from-home measure.** These are columns of `inputs/cells.csv`, and `04_estimate.py` names them in its calls to `run(...)` and `var(...)`:
  - exposure: `ai`, `ai_pub_r1`, `ai_task_r2`, `ai_task_r1`;
  - weights: `w`, `w_ia` to `w_iiib`, `w_param`, `emp22`;
  - work-from-home: `wfh`, `wfh_v1`, `wfh_v2`.

## Inputs (layout under `inputs/`; addresses, dates and SHA-256 in `inputs/SOURCES.tsv`)

| Folder | What | How to get it |
|---|---|---|
| `oews/oesmYYin4/` | BLS OEWS national industry-specific estimates, May 2018 to May 2025 (`oesm18in4.zip` to `oesm25in4.zip`, unzipped) | Public, at https://www.bls.gov/oes/tables.htm. bls.gov refuses scripts, so download in a browser. The SHA-256 of the copies used (downloaded on 11 December 2026) are in `inputs/SOURCES.tsv`. |
| `naics/` | Census Bureau NAICS concordances, 2012 to 2017 and 2017 to 2022 | Public, https://www.census.gov/naics/concordances/ (fetched by script) |
| `soc/` | BLS SOC 2010 to 2018 crosswalk | Public, BLS SOC page |
| `eloundou/` | Eloundou et al. exposure: `occ_level.csv` and the task file `full_labelset.tsv` | Public, GitHub repository openai/GPTs-are-GPTs, `data/` |
| `wfh/` | WFH Map Category A pack (Hansen, Lambert, Bloom, Davis, Sadun and Taska) and Dingel-Neiman `occupations_workathome.csv` | Public: https://wfhmap.com/data/ (free download) and GitHub jdingel/DingelNeiman-workathome |
| `cpi/` | CPI-U, FRED CPIAUCSL and CPIAUCNS | Public, FRED |

What is not reproduced is the authors' work-from-home exposure, built from Revelio postings by detailed occupation (Revelio Labs, commercial). Access is through a Revelio Labs licence. Here it is replaced by the WFH Map share of postings offering remote or hybrid work, by 3-digit SOC, averaged over January 2021 to November 2022.

## Result

See `out/checks.txt`. The main output misses. Table 3 column (2), 2025 x AI exposure: ours -0.0433 (s.e. 0.0593), paper -0.083 (s.e. 0.037). The match band is -0.0797 to -0.0863.

The chain runs from raw public data to the main output. Four marks qualify it:
- the sample is not pinned (cells +5 percent);
- the exposure is not pinned (moment gap 0.020);
- the weights are not pinned (P10 to P90 contrast 0.394 against about 0.605 implied);
- the work-from-home input is a stand-in.

The variants in `out/diagnostics.csv` are reported only. None was used to pick a result.
