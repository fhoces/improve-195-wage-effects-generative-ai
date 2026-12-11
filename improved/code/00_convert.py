"""Read each OEWS nat4d workbook once and save it as a CSV (all columns as text) for speed."""
import sys, glob, os, pandas as pd
W = sys.argv[1]
os.makedirs(f"{W}/inputs/cache", exist_ok=True)   # added by the census project when the code was published (11 December 2026)
for f in sorted(glob.glob(f"{W}/inputs/oews/oesm*in4/oesm*in4/nat4d_M20*_dl.xlsx")):
    y = os.path.basename(f)[7:11]
    out = f"{W}/inputs/cache/nat4d_{y}.csv"
    if os.path.exists(out): continue
    df = pd.read_excel(f, dtype=str)
    df.columns = [c.upper() for c in df.columns]
    df.to_csv(out, index=False)
    print(y, df.shape, list(df.columns))
