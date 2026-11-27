"""Aplatit le classeur BDEF 2023 (ANSD) en CSV : une ligne par (region, indicateur, valeur).
Usage : python scripts/make_flat_csv.py BDEF.xlsx data/bdef_flat.csv"""
import sys, pandas as pd
src, dst = sys.argv[1], sys.argv[2]
rows = []
for name, df in pd.read_excel(src, sheet_name=None, header=None).items():
    for _, r in df.iterrows():
        vals = [v for v in r.tolist() if pd.notna(v)]
        if len(vals) >= 2 and isinstance(vals[-1], (int, float)):
            rows.append({"feuille": name, "region": str(vals[0]), "valeur": float(vals[-1])})
pd.DataFrame(rows).to_csv(dst, index=False); print(len(rows), "lignes ->", dst)
