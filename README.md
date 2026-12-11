# Improvement of "The Wage Effects of Generative AI" (Azar, Giné and Sanz-Espín)

Version of August 21, 2026.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds the code of one improvement made by the census of quantitative analyses of AI and the US economy.
It was carried out on 11 December 2026. It holds code and our outputs, and no input data.

## What is original and what is improved

| Folder | What it holds | Who wrote it |
|---|---|---|
| `original/` | A README: the authors published no code or data | (nothing of the authors' to copy) |
| `improved/` | Python code for the OEWS part of the paper, from the public BLS files to Table 3 and Table 10: the occupation by industry panel for May 2018 to May 2025, the code harmonization of Appendix B, the Eloundou exposure index, a public work-from-home measure, the inverse-probability weights and the estimates; our outputs; the list of choices; tests on made-up inputs | the census project |

## How to get the data

All inputs are public; `improved/README.md` gives the layout and `improved/inputs/SOURCES.tsv` the addresses, dates and
SHA-256 of the copies used.

- BLS OEWS national industry-specific estimates, May 2018 to May 2025 (https://www.bls.gov/oes/tables.htm). The BLS
  site refuses scripts, so these are downloaded in a browser.
- Census Bureau NAICS concordances, the BLS SOC 2010 to 2018 crosswalk, FRED's CPI-U: by script.
- Eloundou and others, exposure files (GitHub repository openai/GPTs-are-GPTs).
- WFH Map (wfhmap.com) and Dingel and Neiman's work-at-home file (GitHub jdingel/DingelNeiman-workathome).

Not reproduced: the authors' work-from-home exposure, built from Revelio Labs postings (commercial, through a Revelio
licence). A public measure stands in for it.

## Running

Python 3 with pandas, numpy and openpyxl. From `improved/`, run `code/00_convert.py` to `code/04_estimate.py` in order,
each with the folder as its argument, then `test/test_all.py`. The census project ran the whole chain again from a
separate copy: every output file a script writes came out the same.
