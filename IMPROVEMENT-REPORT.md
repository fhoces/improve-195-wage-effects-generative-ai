# Improvement report: The Wage Effects of Generative AI

| | |
|---|---|
| Study | The Wage Effects of Generative AI |
| Authors | José Azar, Mireia Giné and Javier Sanz-Espín, 2026 |
| Version used | Version of August 21, 2026 |
| Census score before | 2 of 6: method described in detail, no code or data published |
| Census score after | 4 of 6: the chain runs from public raw data to the main output and does not match it (-0.043 against -0.083); marks "our code", "sample not pinned", "exposure not pinned", "weights not pinned", "work-from-home stand-in" |
| Date | 11 December 2026 |
| Done by | Claude Opus 5.5 (search, plan, code and checks), under the census project's improvement protocol |
| Cost | 8.91 dollars at list prices: 3.91 for the search and plan, 5.00 for the code and checks |

## 1. Summary
The paper finds that moving from the 10th to the 90th percentile of exposure to generative AI goes with a 4.9 percent
wage decline in occupation by industry cells of the BLS OEWS. Its main estimate is the 2025 coefficient on AI exposure in
Table 3, column (2): -0.083 (standard error 0.037). The authors published no code or data. This repository adds code for
the whole OEWS chain, run on the public files. It gives -0.043 (standard error 0.059), outside the match band of
-0.0797 to -0.0863. The study moves from 2 to 4 of 6: the chain runs and does not match.

## 2. What the authors published
The paper only. See `original/README.md`.

## 3. What was improved
Five scripts and three helpers: the OEWS panel for May 2018 to May 2025 with the SOC and NAICS harmonization of the
paper's Appendix B; the exposure index of Eloundou and others mapped to the panel's occupations; a public work-from-home
measure; the inverse-probability weights of equation (3.2) with kernel densities; and the two-way fixed-effects
estimates of Table 3 and Table 10 with standard errors clustered by three-digit industry.

## 4. How it was checked
Our numbers against the paper's (all in `improved/out/checks.txt`):
- Sample: 26,016 observations against 24,736; 3,252 cells against 3,092; 438 occupations against 431; 37 industries
  against 37. The extremes of Table 1 match exactly: largest employment cell 883,360, smallest 30, highest real wage
  39.499; lowest real wage 2.452 against 2.453. The sample is about 5 percent too large and the cause was not found.
- Exposure (Eloundou beta): mean 0.450 against 0.448, standard deviation 0.222 against 0.226, median 0.500 against
  0.520, 25th percentile 0.342 against 0.334, 75th percentile 0.576 against 0.576.
- Main output, Table 3 column (2), 2025: -0.043 against -0.083, a miss. The earlier years: 2018 0.103 against 0.016,
  2019 0.070 against 0.016, 2020 0.051 against -0.004, 2021 -0.029 against -0.005, 2023 -0.046 against -0.036, 2024
  -0.079 against -0.114.
- Other columns: pooled wage -0.056 against -0.078; pooled employment -0.056 against -0.188; employment in 2025 -0.089
  against -0.081. Table 10: parametric weights -0.100 against -0.116; no inverse-probability weights -0.030 against
  -0.021; no work-from-home control -0.063 against -0.094.
- Variants of the 2025 coefficient over the unstated choices range from -0.014 to -0.102; four fall inside the band. They
  are reported, not used to choose: every choice was fixed and its list hashed before the first wage regression.
- The code passes tests on made-up inputs (planted coefficients recovered, hand-built code maps). The census project ran
  the chain again from a separate copy with the same results.

## 5. What it does not do
It does not reproduce the -0.083. The result turns on choices the paper does not state: the covariates of the weight
model (named only broadly) and the exact exposure variant. Two of the paper's inputs are not pinned down: the sample
comes out 5 percent larger, and the spread of exposure under the regression weights (0.394 from the 10th to the 90th
percentile) is well below what the paper's 4.9 percent implies (about 0.6). The authors' Revelio work-from-home measure
is replaced by the WFH Map share of remote or hybrid postings by three-digit occupation, January 2021 to November 2022;
its mean is 0.131 against the paper's 0.022. The Revelio results of the paper are not touched.

## 6. Choices the paper does not state
All in `improved/out/choices.tsv`. The main ones: industries as coded in the BLS files (37 in all eight years, the
paper's count); BLS aggregate occupation codes dropped; top-coded wages dropped (the Table 1 maximum supports this); the
published Eloundou beta column; the weight model's covariates (work from home with two-digit occupation and industry
dummies); clustering by three-digit industry. The census project's lead ruled on the work-from-home stand-in, on going
past the sample and exposure checks with the gaps marked, and on the match rule (the coefficient within 4 percent).

## 7. How to get the data
See the README: every input is public; the BLS files are downloaded in a browser.

## 8. How to run it
Python 3; the commands are in `improved/README.md`.

## 9. Files
`original/README.md`: what the authors published. `improved/code/`: the scripts. `improved/out/`: our outputs, checks
and choices. `improved/test/`: the tests on made-up inputs. `improved/inputs/SOURCES.tsv`: every input with its source
and hash.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 4 of 6, does not change.
