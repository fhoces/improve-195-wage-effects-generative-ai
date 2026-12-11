"""Tests on made-up inputs only. Results go to test/RESULT.txt as passed or failed (no numbers).
Run: python3 -I test/test_all.py <improve folder>"""
import sys, os
import numpy as np
W = sys.argv[1]
sys.path.insert(0, os.path.join(W, 'code'))
from estimator import fe_wls
from harmonize import soc_maps, naics4_maps
from weights import wq
res = []

# 1. estimator: made-up panel, planted effects, no noise
rng = np.random.default_rng(7)
nc, T = 300, 8
ind = rng.integers(0, 12, nc)
ai = rng.uniform(0, 1, nc)
wf = rng.uniform(0, .3, nc)
cid = np.repeat(np.arange(nc), T); yr = np.tile(np.arange(T), nc)
alpha = rng.normal(0, 1, nc)[cid]
lam = rng.normal(0, 1, (12, T))[ind[cid], yr]
bet = np.array([.03, -.02, .01, .0, 0, -.05, -.09, -.12])
th = np.array([.2, -.1, .3, .05, 0, .4, -.3, .25])
y = alpha + lam + bet[yr] * ai[cid] + th[yr] * wf[cid]
X = np.column_stack([ai[cid] * (yr == t) for t in range(T) if t != 4] + [wf[cid] * (yr == t) for t in range(T) if t != 4])
w = rng.uniform(1, 50, nc)[cid]
b, se, r2, n, it = fe_wls(y, X, cid, ind[cid] * 100 + yr, w, ind[cid] // 3)
plant = np.r_[np.delete(bet, 4), np.delete(th, 4)]
res.append(('estimator returns the planted coefficients to 1e-8 (made-up panel, no noise)', np.abs(b - plant).max() < 1e-8))
# weights that vary over years within a cell (convergence of the alternating projections)
w2 = rng.uniform(1, 50, nc * T)
b2, *_ = fe_wls(y, X, cid, ind[cid] * 100 + yr, w2, ind[cid] // 3)
res.append(('estimator with weights varying within cells returns the planted coefficients to 1e-8', np.abs(b2 - plant).max() < 1e-8))

# 2. SOC rule A1 on hand-built pairs: A->X (1:1), B->Y, C->Y (many to one), D->Z1, D->Z2 (one to many), E->Z2 too
m10, m18 = soc_maps([('A', 'X'), ('B', 'Y'), ('C', 'Y'), ('D', 'Z1'), ('D', 'Z2'), ('E', 'Z2')])
ok = (m10 == {'A': 'X', 'B': 'Y', 'C': 'Y', 'D': 'D', 'E': 'Z2'}) and (m18 == {'X': 'X', 'Y': 'Y', 'Z1': 'D'})
res.append(('SOC rule A1 on hand-built pairs (1:1, many to one, one to many, a 2018 code with disagreeing sources dropped)', ok))

# 3. NAICS: six-digit pairs collapsed to four digits
n17, n22 = naics4_maps([('511110', '513110'), ('511120', '513120'), ('515210', '516210'), ('519130', '516210'), ('519130', '519290'), ('519120', '519210')])
ok = n17 == {'5111': '5131', '5152': '5162', '5191': '5191'} and n22 == {'5131': '5131', '5192': '5191'}
res.append(('NAICS four-digit directional rule on hand-built pairs (5162 dropped: sources disagree)', ok))

# 4. weighted percentile
ok = wq(np.array([1., 2., 3., 4.]), np.array([1., 1., 1., 1.]), .5) == 2. and wq(np.array([1., 2.]), np.array([1., 3.]), .3) == 2.
res.append(('weighted percentile on hand-built values', ok))

txt = ['MADE UP, FOR EXECUTION ONLY: every test below runs on made-up or hand-built inputs.'] + \
      [f'{"passed" if r else "failed"}: {name}' for name, r in res]
open(os.path.join(W, 'test/RESULT.txt'), 'w').write('\n'.join(txt) + '\n')
print('\n'.join(txt))
