"""Actions 7 to 9: work-from-home measures (baseline and variants), cell-level data, inverse-probability weights for
each pre-listed reading of X, and gate G3 on the regression-weighted P10 to P90 exposure contrast. No wage used.
Writes inputs/cells.csv (one row per cell: exposure variants, WFH variants, 2022 employment, weights),
out/g3_contrast.csv, out/g3_verdict.txt. Run: python3 -I code/03_weights.py <improve folder>"""
import sys, os
import numpy as np, pandas as pd
W = sys.argv[1]
sys.path.insert(0, os.path.join(W, 'code'))
from harmonize import soc_maps
from weights import np_weights, param_weights, wq

p = pd.read_csv(f'{W}/inputs/panel_N2_S1_T1_Y1.csv', dtype={'occ': str, 'ind': str})
cell = p[p.year == 2022][['occ', 'ind', 'emp']].rename(columns={'emp': 'emp22'}).reset_index(drop=True)

# exposure: chosen (dv_rating_beta r2) and the other beta variants
ol = pd.read_csv(f'{W}/inputs/eloundou/occ_level.csv').set_index('O*NET-SOC Code')
fl = pd.read_csv(f'{W}/inputs/eloundou/full_labelset.tsv', sep='\t', index_col=0).drop_duplicates(['O*NET-SOC Code', 'Task ID'])
tb = fl.groupby('O*NET-SOC Code').beta.mean()


def to6(s, rule):
    s = s.dropna()
    m = s.groupby(s.index.str[:7]).mean()
    if rule == 'r2':
        d = s[s.index.str.endswith('.00')]
        m.loc[d.index.str[:7]] = d.values
    return m


EXP = {'ai': to6(ol.dv_rating_beta, 'r2'), 'ai_pub_r1': to6(ol.dv_rating_beta, 'r1'),
       'ai_task_r2': to6(tb, 'r2'), 'ai_task_r1': to6(tb, 'r1')}
for k, v in EXP.items():
    cell[k] = cell.occ.map(v)

# work-from-home: baseline WFH Map 3-digit, Jan 2021 to Nov 2022; variants
wm = pd.read_excel(f'{W}/inputs/wfh/wfhmap_cat_a.xlsx', sheet_name='us_occ_by_month', dtype={'SOC 2018 3-Digit Minor Group': str})
wm['ym'] = wm.Year * 100 + pd.to_datetime(wm.Month, format='%b').dt.month
g = wm[(wm.ym >= 202101) & (wm.ym <= 202211)].groupby('SOC 2018 3-Digit Minor Group').Percent.mean() / 100
codes = set(g.index)


def minor(o):
    for c in (o[:5] + '00', o[:4] + '000'):
        if c in codes:
            return c


cell['wfh'] = cell.occ.map(minor).map(g)
wd = pd.read_excel(f'{W}/inputs/wfh/wfhmap_cat_a.xlsx', sheet_name='us_occ_detailed', dtype={'SOC 2018 5-Digit Code': str})
cell['wfh_v1'] = cell.occ.map(wd.set_index('SOC 2018 5-Digit Code')['WFH Share 2017-2019 (%)'] / 100)
dn = pd.read_csv(f'{W}/inputs/wfh/occupations_workathome.csv')
dn6 = dn.groupby(dn.onetsoccode.str[:7]).teleworkable.mean()
x = pd.read_excel(f'{W}/inputs/soc/soc_2010_to_2018_crosswalk.xlsx', header=8, dtype=str)
x.columns = ['s10', 't10', 's18', 't18']
x = x.dropna(subset=['s10', 's18'])
map10, _ = soc_maps(zip(x.s10, x.s18))
dnh = pd.DataFrame({'h': [map10.get(c) for c in dn6.index], 'v': dn6.values}).dropna().groupby('h').v.mean()
cell['wfh_v2'] = cell.occ.map(dnh)
assert cell.wfh.notna().all() and cell.ai.notna().all()

cell['soc2'] = cell.occ.str[:2]
cell['n2'] = cell.ind.str[:2]
cell['n3'] = cell.ind.str[:3]
XR = {'i': ['soc2', 'n2'], 'ii': ['soc2', 'n3'], 'iii': ['soc2']}


def design(c, cats, wfhcol):
    parts = [np.ones((len(c), 1))]
    if wfhcol:
        parts.append(c[[wfhcol]].values)
    for k in cats:
        parts.append(pd.get_dummies(c[k], drop_first=True).values.astype(float))
    return np.hstack(parts)


rows = []
for xr, cats in XR.items():
    for rw in ['a', 'b']:
        om = np_weights(cell.ai.values, design(cell, cats, 'wfh'), cell.emp22.values if rw == 'a' else None)
        w = om * cell.emp22.values
        cell[f'w_{xr}{rw}'] = w
        con = wq(cell.ai.values, w, .9) - wq(cell.ai.values, w, .1)
        rows.append(dict(reading=f'({xr})({rw})', p10=wq(cell.ai.values, w, .1), p90=wq(cell.ai.values, w, .9), contrast=con,
                         in_band=0.601 <= con <= 0.614, omega_min=om.min(), omega_max=om.max()))
r = pd.DataFrame(rows)
band = r[r.in_band]
if '(i)(a)' in set(band.reading):
    pick, mark = '(i)(a)', ''
elif len(band):
    pick, mark = band.loc[(band.contrast - .6075).abs().idxmin(), 'reading'], ''
else:
    pick, mark = '(i)(a)', 'weights not pinned'
key = pick.replace('(', '').replace(')', '')
cell['w'] = cell[f'w_{key}']
cats = XR[key[:-1]]
# parametric (Table 10 col 2), same X reading; weights for variants
cell['w_param'] = param_weights(cell.ai.values, design(cell, cats, 'wfh'), cell.emp22.values if key[-1] == 'a' else None) * cell.emp22.values
for e in ['ai_pub_r1', 'ai_task_r2', 'ai_task_r1']:
    cell[f'w_{e}'] = np_weights(cell[e].values, design(cell, cats, 'wfh'), cell.emp22.values if key[-1] == 'a' else None) * cell.emp22.values
for v in ['wfh_v1', 'wfh_v2']:
    ok = cell[v].notna().values
    ww = np.full(len(cell), np.nan)
    ww[ok] = np_weights(cell.ai.values[ok], design(cell[ok], cats, v), cell.emp22.values[ok] if key[-1] == 'a' else None) * cell.emp22.values[ok]
    cell[f'w_{v}'] = ww
cell['w_v3'] = np_weights(cell.ai.values, design(cell, cats, None), cell.emp22.values if key[-1] == 'a' else None) * cell.emp22.values
cell.to_csv(f'{W}/inputs/cells.csv', index=False)
r.to_csv(f'{W}/out/g3_contrast.csv', index=False)
wst = cell.wfh
wtab = (f'WFH baseline moments (2022 employment weights; information only, Table 1: mean 0.022, SD 0.018, max 0.179, min 0.000): '
        f'mean {np.average(wst, weights=cell.emp22):.3f}, SD {np.sqrt(np.average((wst - np.average(wst, weights=cell.emp22)) ** 2, weights=cell.emp22)):.3f}, '
        f'max {wst.max():.3f}, min {wst.min():.3f}; cells with V1 {cell.wfh_v1.notna().sum()}, with V2 {cell.wfh_v2.notna().sum()} of {len(cell)}')
v = (r.to_string(index=False) + f'\nG3: band 0.601 to 0.614; chosen {pick}' + (f' ({mark})' if mark else ' (in band)') + '\n' + wtab + '\n')
open(f'{W}/out/g3_verdict.txt', 'w').write(v)
print(v)
