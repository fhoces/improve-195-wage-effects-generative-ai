"""Actions 1, 3, 4, 5: inventory of the OEWS files, harmonized occupation and industry codes (Appendix B), the
balanced panel (A2, A3), and gate G1 on the sample counts, for a pre-listed grid of readings (out/choices.tsv).
Uses no wage values except to tell missing from present. Writes out/inventory.txt, out/soc_map.csv,
out/naics_map.csv, out/g1_counts.csv, out/g1_drops.txt and inputs/panel_<reading>.csv.
Run: python3 -I code/01_panel.py <improve folder>   (needs code/00_convert.py run first)"""
import sys, os, itertools
import numpy as np, pandas as pd
W = sys.argv[1]
sys.path.insert(0, os.path.join(W, 'code'))
from harmonize import soc_maps, naics4_maps

YEARS = list(range(2018, 2026))
SECT = ['51', '52', '53', '54', '55', '56']
TOP = {y: (100.0 if y <= 2021 else 115.0) for y in YEARS}   # field descriptions of each file

# ---- inputs
raw = {}
for y in YEARS:
    d = pd.read_csv(f'{W}/inputs/cache/nat4d_{y}.csv', dtype=str)
    g = 'OCC_GROUP' if 'OCC_GROUP' in d else 'O_GROUP'
    d = d[(d[g].str.lower() == 'detailed') & d.NAICS.str[:2].isin(SECT)].copy()
    d['year'] = y
    raw[y] = d[['year', 'NAICS', 'NAICS_TITLE', 'OCC_CODE', 'OCC_TITLE', 'TOT_EMP', 'H_MEDIAN']]
x = pd.read_excel(f'{W}/inputs/soc/soc_2010_to_2018_crosswalk.xlsx', header=8, dtype=str)
x.columns = ['s10', 't10', 's18', 't18']
x = x.dropna(subset=['s10', 's18'])
S10, S18 = set(x.s10), set(x.s18)
map10, map18 = soc_maps(zip(x.s10, x.s18))
c = pd.read_excel(f'{W}/inputs/naics/2017_to_2022_NAICS.xlsx', header=2, dtype=str).iloc[:, [0, 2]]
c.columns = ['a', 'b']
c = c.dropna()
c = c[c.a.str.match(r'^\d{6}$') & c.b.str.match(r'^\d{6}$')]
nmap17, nmap22 = naics4_maps(zip(c.a, c.b))
onet = pd.read_csv(f'{W}/inputs/eloundou/occ_level.csv')
EXPO = set(onet['O*NET-SOC Code'].str[:7])

# ---- inventory
inv = []
pd.DataFrame([dict(soc2010=k, harmonized=v) for k, v in map10.items()]).to_csv(f'{W}/out/soc_map_2010.csv', index=False)
sm = pd.DataFrame([dict(code=k, system='2010', harmonized=v) for k, v in map10.items()] +
                  [dict(code=k, system='2018', harmonized=v) for k, v in map18.items()] +
                  [dict(code=k, system='2018', harmonized='DROPPED (sources disagree)') for k in S18 - set(map18)])
sm.to_csv(f'{W}/out/soc_map.csv', index=False)
os.remove(f'{W}/out/soc_map_2010.csv')
nm = pd.DataFrame([dict(code4=k, system='2017', harmonized=v) for k, v in sorted(nmap17.items()) if k[:2] in SECT] +
                  [dict(code4=k, system='2022', harmonized=v) for k, v in sorted(nmap22.items()) if k[:2] in SECT])
n22all = {b[:4] for b in c.b}
nm = pd.concat([nm, pd.DataFrame([dict(code4=k, system='2022', harmonized='DROPPED (sources disagree)')
                                  for k in sorted(n22all - set(nmap22)) if k[:2] in SECT])])
nm.to_csv(f'{W}/out/naics_map.csv', index=False)
for y in YEARS:
    d = raw[y]
    oc = set(d.OCC_CODE)
    inv.append(f'May {y}: nat4d_M{y}_dl.xlsx; detailed rows in NAICS 51-56: {len(d)}; four-digit codes: {d.NAICS.nunique()}; '
               f'occupation codes: {len(oc)} (only in SOC 2010: {len(oc & (S10 - S18))}, only in SOC 2018: {len(oc & (S18 - S10))}, '
               f'in both: {len(oc & S10 & S18)}, in neither (OES aggregates): {len(oc - S10 - S18)}); '
               f"H_MEDIAN '*': {(d.H_MEDIAN == '*').sum()}, '#': {(d.H_MEDIAN == '#').sum()} (top code ${TOP[y]:.2f}); "
               f"TOT_EMP '**': {(d.TOT_EMP == '**').sum()}")
sets = {y: set(raw[y].NAICS) for y in YEARS}
inv.append('Four-digit codes in 51-56 present in all eight files as coded: %d' % len(set.intersection(*sets.values())))
inv.append('Codes only in May 2018-2021: ' + ', '.join(sorted(set.union(*[sets[y] for y in YEARS[:4]]) - set.union(*[sets[y] for y in YEARS[4:]]))))
inv.append('Codes only in May 2022-2025: ' + ', '.join(sorted(set.union(*[sets[y] for y in YEARS[4:]]) - set.union(*[sets[y] for y in YEARS[:4]]))))
inv.append('NAICS 2017 to 2022 four-digit map (51-56, changed codes only): ' +
           '; '.join(f'{r.code4} ({r.system}) -> {r.harmonized}' for r in nm.itertuples() if r.code4 != r.harmonized))
nsplit = int((x.groupby('s10').s18.nunique() > 1).sum())
inv.append(f'SOC map: {len(map10)} 2010 codes ({nsplit} split into several 2018 codes, kept as the 2010 code); '
           f'{len(map18)} 2018 codes assigned, {len(S18 - set(map18))} 2018 codes dropped (sources disagree)')
open(f'{W}/out/inventory.txt', 'w').write('\n'.join(inv) + '\n')
print('\n'.join(inv))


# ---- harmonize and build one reading
def soc_h(code, y, agg, yread='Y1'):
    if y == 2018:
        order = [('10', code in S10)]
    elif yread == 'Y2' and y in (2019, 2020):
        order = [('10', code in S10), ('18', code in S18)]
    else:
        order = [('18', code in S18), ('10', code in S10)]
    for sysm, ok in order:
        if ok:
            return (map10 if sysm == '10' else map18).get(code)   # None when a 2018 code is dropped
    return code if agg == 'S2' else None


def naics_h(code, y, nread):
    if nread == 'N2' or not code[:4].isdigit() or code[4:] != '00':
        return code
    m = nmap17 if y <= 2021 else nmap22
    h = m.get(code[:4], code[:4] if code[:4] not in n22all or y <= 2021 else None)
    return None if h is None else h + '00'


def build(agg, nread, top, yread):
    rows = []
    for y in YEARS:
        d = raw[y].copy()
        d['occ'] = [soc_h(o, y, agg, yread) for o in d.OCC_CODE]
        d['ind'] = [naics_h(n, y, nread) for n in d.NAICS]
        d = d.dropna(subset=['occ', 'ind'])
        if top == 'T2':
            d.loc[d.H_MEDIAN == '#', 'H_MEDIAN'] = str(TOP[y])
        d['wage'] = pd.to_numeric(d.H_MEDIAN, errors='coerce')
        d['emp'] = pd.to_numeric(d.TOT_EMP, errors='coerce')
        d['topcoded'] = (raw[y].loc[d.index, 'H_MEDIAN'] == '#').astype(int)
        d = d.dropna(subset=['wage', 'emp'])
        d = d[d.emp > 0]
        d['ew'] = d.emp * d.wage
        a = d.groupby(['occ', 'ind', 'year'], as_index=False).agg(emp=('emp', 'sum'), ew=('ew', 'sum'),
                                                                 n_src=('emp', 'size'), topcoded=('topcoded', 'max'))
        a['wage'] = a.ew / a.emp
        rows.append(a.drop(columns='ew'))
    p = pd.concat(rows)
    n = p.groupby(['occ', 'ind']).year.transform('nunique')
    return p[n == len(YEARS)].copy()


def counts(p):
    return dict(obs=len(p), cells=p.groupby(['occ', 'ind']).ngroups, occs=p.occ.nunique(), inds=p.ind.nunique())


TARGET = dict(obs=24736, cells=3092, occs=431, inds=37)
res, panels = [], {}
for yread, agg, nread, top in itertools.product(['Y1', 'Y2'], ['S1', 'S2'], ['N1', 'N2'], ['T1', 'T2']):
    key = f'{nread}_{agg}_{top}_{yread}'
    p = build(agg, nread, top, yread)
    pb = counts(p)
    pe = p[p.occ.isin(EXPO)]
    ce = counts(pe)
    gaps = {k: abs(ce[k] - TARGET[k]) / TARGET[k] for k in TARGET}
    res.append(dict(reading=key, **{f'balance_{k}': v for k, v in pb.items()}, **{f'expo_{k}': v for k, v in ce.items()},
                    max_rel_gap=max(gaps.values()), exact=all(ce[k] == TARGET[k] for k in TARGET)))
    panels[key] = pe
    pe.to_csv(f'{W}/inputs/panel_{key}.csv', index=False)
r = pd.DataFrame(res)
r.to_csv(f'{W}/out/g1_counts.csv', index=False)
print(r.to_string(index=False))
# drops worth seeing: largest 2022 occupations (all industries summed) not in the balanced exposure sample, per reading
out = []
d22 = raw[2022].copy()
d22['emp'] = pd.to_numeric(d22.TOT_EMP, errors='coerce')
big = d22.groupby(['OCC_CODE', 'OCC_TITLE']).emp.sum().sort_values(ascending=False)
for key, pe in panels.items():
    kept = set(pe.occ)
    miss = [(o, t, e) for (o, t), e in big.items() if o not in kept][:10]
    out.append(f'{key}: ten largest 2022 occupations (51-56 total employment) not in the sample: ' +
               '; '.join(f'{o} {t} ({e:,.0f})' for o, t, e in miss))
open(f'{W}/out/g1_drops.txt', 'w').write('\n'.join(out) + '\n')
print('\n'.join(out[:2]))
