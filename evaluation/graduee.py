"""Détection selon l'intensité de l'incident (réponse à la remarque sur l'ampleur des incidents).
Usage : python evaluation/graduee.py  (depuis la racine du dépôt) -> evaluation/graduee.json"""
import json, sys, numpy as np, pandas as pd
sys.path.insert(0, "evaluation")
import simulate as S

def run(seed, kind, level, absf_fresh=0.0):
    rng = np.random.default_rng(1000 + seed)
    days = list(range(S.START_INJ + 4, S.DAYS - 2, 6))  # 14 jours d'injection espacés de 6 jours
    M = []
    for d in range(S.DAYS):
        df = S.make_batch(d, rng); delay = 360 + rng.uniform(-15, 15); nl = None
        if d in days:
            if kind == "volume": df = df.sample(frac=1 - level, random_state=int(rng.integers(1e9)))
            elif kind == "fraicheur": delay += level
            elif kind == "null":
                idx = df.sample(frac=level, random_state=int(rng.integers(1e9))).index; df.loc[idx, "valeur"] = np.nan
            elif kind == "echelle": df["valeur"] = df["valeur"] * level
        M.append(S.metrics(df, delay, set(S.REF_EDGES)))
    wd = [d % 7 for d in range(S.DAYS)]
    sig = {"volume": [m["volume"] for m in M], "fraicheur": [m["fraicheur"] for m in M],
           "null": [m["null"] for m in M], "echelle": [m["median"] for m in M]}[kind]
    absf = {"fraicheur": absf_fresh, "null": 0.01}.get(kind, 0.0)
    side = "up" if kind in ("fraicheur", "null") else "both"
    A = set(S.det_mad(sig, wd, k=3.0, window=8, absf=absf, side=side))
    tp = sum(1 for d in days if d in A or d + 1 in A)
    win = {d + o for d in days for o in (0, 1)}
    fp = len([a for a in A if a not in win and a >= S.START_INJ])
    return tp / len(days), fp

levels = {"volume": [0.05, 0.10, 0.20, 0.30, 0.50], "fraicheur": [15, 30, 60, 120, 360],
          "null": [0.02, 0.05, 0.10, 0.20], "echelle": [1.2, 1.5, 2, 10]}
out = {}
for kind, L in levels.items():
    for lv in L:
        r = [run(s, kind, lv) for s in range(20)]
        out[f"{kind}:{lv}"] = {"rappel": float(np.mean([x[0] for x in r])), "fa_par_run": float(np.mean([x[1] for x in r]))}
        print(kind, lv, round(out[f"{kind}:{lv}"]["rappel"], 3), round(out[f"{kind}:{lv}"]["fa_par_run"], 2))
    if kind == "fraicheur":
        for lv in L:
            r = [run(s, kind, lv, absf_fresh=30) for s in range(20)]
            out[f"fraicheur_plancher30:{lv}"] = {"rappel": float(np.mean([x[0] for x in r])), "fa_par_run": float(np.mean([x[1] for x in r]))}
            print("fraicheur+plancher30", lv, round(out[f"fraicheur_plancher30:{lv}"]["rappel"], 3), round(out[f"fraicheur_plancher30:{lv}"]["fa_par_run"], 2))
json.dump(out, open("evaluation/graduee.json", "w"), indent=1)
