"""Action 6, gate G2: exposure variant and O*NET-SOC to six-digit rule, chosen on Table 1 and Figure 1 moments
(2022 employment weights, cell level; no wage used). Writes out/g2_exposure.csv, out/g2_verdict.txt,
inputs/exposure_chosen.csv. Run: python3 -I code/02_exposure.py <improve folder>"""
import sys
import numpy as np, pandas as pd
W = sys.argv[1]
p = pd.read_csv(f'{W}/inputs/panel_N2_S1_T1_Y1.csv', dtype={'occ': str, 'ind': str})
cell = p[p.year == 2022][['occ', 'ind', 'emp']].rename(columns={'emp': 'emp22'})
ol = pd.read_csv(f'{W}/inputs/eloundou/occ_level.csv')
fl = pd.read_csv(f'{W}/inputs/eloundou/full_labelset.tsv', sep='\t', index_col=0)
fl = fl.drop_duplicates(['O*NET-SOC Code', 'Task ID'])
hm = {'alpha': {'E0': 0, 'E1': 1, 'E2': 0}, 'beta': {'E0': 0, 'E1': 1, 'E2': .5}, 'gamma': {'E0': 0, 'E1': 1, 'E2': 1}}
for k, m in hm.items():
    fl[f'h_{k}'] = fl.human_labels.map(m)
tasks = fl.groupby('O*NET-SOC Code')[['alpha', 'beta', 'gamma', 'h_alpha', 'h_beta', 'h_gamma']].mean()
tasks.columns = ['task_gpt4_' + c for c in ['alpha', 'beta', 'gamma']] + ['task_human_' + c for c in ['alpha', 'beta', 'gamma']]
onet = ol.set_index('O*NET-SOC Code').drop(columns='Title').join(tasks, how='outer')
TGT = dict(mean=.448, sd=.226, min=0., max=1., p50=.520, p25=.334, p75=.576)


def wq(x, w, q):
    o = np.argsort(x); x, w = x[o], w[o]
    c = np.cumsum(w) / w.sum()
    return x[np.searchsorted(c, q - 1e-12)]


def to6(col, rule):
    s = onet[col].dropna()
    six = s.index.str[:7]
    if rule == 'r1':
        return s.groupby(six).mean()
    m = s.groupby(six).mean()
    d00 = s[s.index.str.endswith('.00')]
    m.loc[d00.index.str[:7]] = d00.values
    return m


rows = []
for col in onet.columns:
    for rule in ['r1', 'r2']:
        e = to6(col, rule)
        c = cell.assign(ai=cell.occ.map(e)).dropna()
        x, w = c.ai.values, c.emp22.values
        mu = np.average(x, weights=w)
        st = dict(mean=mu, sd=np.sqrt(np.average((x - mu) ** 2, weights=w) * len(x) / (len(x) - 1)), min=x.min(), max=x.max(),
                  p50=wq(x, w, .5), p25=wq(x, w, .25), p75=wq(x, w, .75))
        gap = max(abs(st[k] - TGT[k]) for k in TGT)
        rows.append(dict(variant=col, rule=rule, cells=len(c), **{k: round(v, 4) for k, v in st.items()}, max_gap=round(gap, 4)))
r = pd.DataFrame(rows).sort_values('max_gap')
r.to_csv(f'{W}/out/g2_exposure.csv', index=False)
b = r.iloc[0]
v = f"G2: best {b.variant} {b.rule}, largest gap {b.max_gap:.4f} ({'PASSES' if b.max_gap <= .005 else 'FAILS'}; rule: at most 0.005)"
open(f'{W}/out/g2_verdict.txt', 'w').write(r.to_string(index=False) + '\n' + v + '\n')
print(r.to_string(index=False)); print(v)
to6(b.variant, b.rule).rename('ai').to_csv(f'{W}/inputs/exposure_chosen.csv')
