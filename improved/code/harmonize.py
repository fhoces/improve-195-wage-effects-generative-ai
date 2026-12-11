"""Code maps of Appendix B: SOC 2010 to 2018 (rule A1) and NAICS 2017 to 2022 at four digits (B.2).
Imported by 01_panel.py and test/test_harmonize.py. Pure functions on lists of code pairs."""
from collections import defaultdict


def soc_maps(pairs):
    """pairs: iterable of (soc2010, soc2018). Returns (map2010, map2018): original code -> harmonized code.
    A1: a 2010 code with several 2018 codes keeps the 2010 code; otherwise it takes its single 2018 code.
    A 2018 code takes the harmonized code of its 2010 sources when they all agree, else it is left out (dropped)."""
    to18, to10 = defaultdict(set), defaultdict(set)
    for a, b in pairs:
        to18[a].add(b)
        to10[b].add(a)
    map10 = {a: (a if len(bs) > 1 else next(iter(bs))) for a, bs in to18.items()}
    map18 = {}
    for b, as_ in to10.items():
        h = {map10[a] for a in as_}
        if len(h) == 1:
            map18[b] = h.pop()
    return map10, map18


def naics4_maps(pairs6):
    """pairs6: iterable of (old6, new6) six-digit concordance rows. Collapsed to four digits, then the same
    directional rule as A1. Returns (map_old, map_new): four-digit code -> harmonized four-digit code."""
    pairs4 = {(a[:4], b[:4]) for a, b in pairs6}
    return soc_maps(pairs4)
