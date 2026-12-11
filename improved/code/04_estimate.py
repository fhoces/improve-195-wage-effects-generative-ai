"""Actions 11 and 12: Table 3 columns (1) to (4), Table 10 columns (2) to (4), the verdict under the match rule
(L3: the 2025 coefficient of column (2) within -0.0797 to -0.0863), and the variants (exposure, weights, WFH).
Writes out/table3_ours.csv, out/table10_ours.csv, out/diagnostics.csv, out/checks.txt.
Run: python3 -I code/04_estimate.py <improve folder>"""
import sys, os
import numpy as np, pandas as pd
W = sys.argv[1]
sys.path.insert(0, os.path.join(W, 'code'))
from estimator import fe_wls
from weights import wq

p = pd.read_csv(f'{W}/inputs/panel_N2_S1_T1_Y1.csv', dtype={'occ': str, 'ind': str})
cell = pd.read_csv(f'{W}/inputs/cells.csv', dtype={'occ': str, 'ind': str})
cpi = pd.read_csv(f'{W}/inputs/cpi/CPIAUCSL.csv')
cpi['d'] = pd.to_datetime(cpi.observation_date)
cpi = cpi[cpi.d.dt.month == 5].set_index(cpi[cpi.d.dt.month == 5].d.dt.year).CPIAUCSL
d = p.merge(cell, on=['occ', 'ind'])
d['lw'] = np.log(d.wage / d.year.map(cpi) * 100)
d['le'] = np.log(d.emp)
d['cid'] = d.occ + '|' + d.ind
d['jt'] = d.ind + '|' + d.year.astype(str)
d['cl'] = d.ind.str[:3]
YRS = [2018, 2019, 2020, 2021, 2023, 2024, 2025]


def run(df, y, ai, wfh, wcol, pooled):
    df = df.dropna(subset=[c for c in [ai, wfh, wcol] if c])
    if pooled:
        df = df[df.year >= 2022]
        post = (df.year >= 2023).astype(float).values
        cols = [df[ai].values * post] + ([df[wfh].values * post] if wfh else [])
        names = ['Post x AI'] + (['Post x WFH'] if wfh else [])
    else:
        cols, names = [], []
        for t in YRS:
            cols.append(df[ai].values * (df.year == t)); names.append(f'{t} x AI')
        if wfh:
            for t in YRS:
                cols.append(df[wfh].values * (df.year == t)); names.append(f'{t} x WFH')
    X = np.column_stack(cols).astype(float)
    w = np.ones(len(df)) if wcol is None else df[wcol].values
    b, se, r2, n, it = fe_wls(df[y].values, X, df.cid.values, df.jt.values, w, df.cl.values)
    return dict(zip(names, b)), dict(zip(names, se)), r2, n, it


PAPER3 = {('(1)', 'Post x AI'): (-0.078, 0.016), ('(1)', 'Post x WFH'): (-0.437, 0.236),
          ('(3)', 'Post x AI'): (-0.188, 0.177), ('(3)', 'Post x WFH'): (1.202, 0.362)}
for col, ai_v, wf_v in [('(2)', [.016, .016, -.004, -.005, -.036, -.114, -.083], [.508, .265, -.061, -.272, .071, -.521, -.860]),
                        ('(4)', [.142, .213, .197, .230, -.117, -.365, -.081], [-1.693, -.597, .415, -.114, .549, 2.353, .705])]:
    for t, a, f in zip(YRS, ai_v, wf_v):
        PAPER3[(col, f'{t} x AI')] = (a, None)
        PAPER3[(col, f'{t} x WFH')] = (f, None)
PAPER_N = {'(1)': 12368, '(2)': 24736, '(3)': 12368, '(4)': 24736}
PAPER_R2 = {'(1)': .987, '(2)': .982, '(3)': .994, '(4)': .988}

rows, log = [], []
for col, y, pooled in [('(1)', 'lw', True), ('(2)', 'lw', False), ('(3)', 'le', True), ('(4)', 'le', False)]:
    b, se, r2, n, it = run(d, y, 'ai', 'wfh', 'w', pooled)
    log.append(f'Table 3 {col}: N {n} (paper {PAPER_N[col]}), R2 {r2:.3f} (paper {PAPER_R2[col]}), projections converged in {it} rounds')
    for k in b:
        pb = PAPER3.get((col, k), (None, None))[0]
        rows.append(dict(column=col, term=k, ours=round(b[k], 4), se=round(se[k], 4), paper=pb))
t3 = pd.DataFrame(rows)
t3.to_csv(f'{W}/out/table3_ours.csv', index=False)
main = t3[(t3.column == '(2)') & (t3.term == '2025 x AI')].ours.iloc[0]
main_se = t3[(t3.column == '(2)') & (t3.term == '2025 x AI')].se.iloc[0]

# Table 10
t10 = []
for col, wcol, wfh, label, paper in [('(2)', 'w_param', 'wfh', 'Parametric IPW', -0.116), ('(3)', 'emp22', 'wfh', 'No IPW, 2022 employment weights', -0.021),
                                     ('(3b)', None, 'wfh', 'No IPW, no weights', -0.021), ('(4)', 'w', None, 'No WFH control (baseline weights)', -0.094)]:
    b, se, r2, n, it = run(d, 'lw', 'ai', wfh, wcol, True)
    t10.append(dict(column=col, label=label, ours=round(b['Post x AI'], 4), se=round(se['Post x AI'], 4), paper=paper, N=n, R2=round(r2, 3)))
t10 = pd.DataFrame(t10)
t10.to_csv(f'{W}/out/table10_ours.csv', index=False)

# variants of the main output (2025 x AI, column 2)
dg = []
def var(kind, name, ai, wfh, wcol):
    b, se, r2, n, it = run(d, 'lw', ai, wfh, wcol, False)
    bp, sep, _, _, _ = run(d, 'lw', ai, wfh, wcol, True)
    dg.append(dict(kind=kind, variant=name, coef_2025=round(b['2025 x AI'], 4), se_2025=round(se['2025 x AI'], 4),
                   coef_2024=round(b['2024 x AI'], 4), pooled=round(bp['Post x AI'], 4), N=n,
                   in_band=-0.0863 <= b['2025 x AI'] <= -0.0797))
var('baseline', 'dv_rating_beta r2, WFH Map 3-digit, weights (i)(a)', 'ai', 'wfh', 'w')
for k in ['ia', 'ib', 'iia', 'iib', 'iiia', 'iiib']:
    var('weights (L2)', f'nonparametric X reading {k}', 'ai', 'wfh', f'w_{k}')
var('weights (L2)', 'parametric, X (i)(a)', 'ai', 'wfh', 'w_param')
var('weights (L2)', 'no IPW, 2022 employment', 'ai', 'wfh', 'emp22')
var('weights (L2)', 'no IPW, no weights', 'ai', 'wfh', None)
for e, nm in [('ai_pub_r1', 'dv_rating_beta r1'), ('ai_task_r2', 'GPT-4 beta recomputed from tasks, r2'), ('ai_task_r1', 'GPT-4 beta recomputed from tasks, r1')]:
    var('exposure', nm, e, 'wfh', f'w_{e}')
var('WFH', 'V1 WFH Map detailed 2017-2019 (cells without a value dropped)', 'ai', 'wfh_v1', 'w_wfh_v1')
var('WFH', 'V2 Dingel-Neiman teleworkable', 'ai', 'wfh_v2', 'w_wfh_v2')
var('WFH', 'V3 no WFH (regression and weight model)', 'ai', None, 'w_v3')
dg = pd.DataFrame(dg)
dg.to_csv(f'{W}/out/diagnostics.csv', index=False)

# contrast and percent
c1 = cell.dropna(subset=['w'])
con = wq(c1.ai.values, c1.w.values, .9) - wq(c1.ai.values, c1.w.values, .1)
con_e = wq(c1.ai.values, c1.emp22.values, .9) - wq(c1.ai.values, c1.emp22.values, .1)
inband = -0.0863 <= main <= -0.0797
out = ['Checks for row 195, The Wage Effects of Generative AI (ours | paper | verdict). Marks: sample not pinned (cells +5 percent); '
       'exposure not pinned (largest moment gap 0.020); weights not pinned (G3); WFH stand-in (WFH Map 3-digit SOC, 2021 to November 2022).',
       f'MAIN OUTPUT, Table 3 column (2), 2025 x AI: {main:.4f} (s.e. {main_se:.4f}) | -0.083 (s.e. 0.037) | match rule L3 (-0.0797 to -0.0863, same sign): '
       + ('MATCH' if inband else 'MISS'),
       f'Counts: observations {len(d)} | 24,736; cells {d.cid.nunique()} | 3,092; occupations {d.occ.nunique()} | 431; industries {d.ind.nunique()} | 37 (gate G1 failed, ruled: go on)',
       f'Pooled observations: {len(d[d.year >= 2022])} | 12,368',
       f'P10 to P90 contrast, regression weights: {con:.3f} | 0.601 to 0.614 implied (G3 failed); with 2022 employment only: {con_e:.3f}',
       f'Percent decline 100[exp(b x contrast) - 1] with our b and our contrast: {100 * (np.exp(main * con) - 1):.2f} | -4.9',
       f'Percent with our b and the implied contrast 0.6075: {100 * (np.exp(main * .6075) - 1):.2f} | -4.9'] + log
out.append('Table 3 (every coefficient; column, term, ours, s.e., paper):')
out += [f'  {r.column} {r.term}: {r.ours:.4f} ({r.se:.4f}) | {r.paper}' for r in t3.itertuples()]
out.append('Table 10 (pooled, Post x AI; ours, s.e. | paper):')
out += [f'  {r.column} {r.label}: {r.ours:.4f} ({r.se:.4f}), N {r.N} | {r.paper}' for r in t10.itertuples()]
out.append('Variants of the main output (reported, never used to pick): see out/diagnostics.csv')
out += [f'  [{r.kind}] {r.variant}: 2025 {r.coef_2025:.4f} ({r.se_2025:.4f}), 2024 {r.coef_2024:.4f}, pooled {r.pooled:.4f}, N {r.N}, in band {r.in_band}' for r in dg.itertuples()]
open(f'{W}/out/checks.txt', 'w').write('\n'.join(out) + '\n')
print('\n'.join(out))
