"""Évaluation QR1 : détection d'incidents injectés sur 120 chargements quotidiens simulés (BDEF ANSD).
Usage : python evaluation/simulate.py  -> écrit evaluation/results.json"""
import json, sys, numpy as np, pandas as pd
DAYS, START_INJ, N0, SEEDS = 120, 28, 177, range(10)
WF = [1.10, 1.05, 1.00, 1.00, 0.95, 0.60, 0.50]  # cycle hebdomadaire (lundi=0)
REF_COLS = ("feuille", "region", "valeur")
REF_EDGES = frozenset({"ingest>raw.bdef_lot", "raw.bdef_lot>spark", "spark>raw.bdef_agg",
                       "raw.bdef_agg>dbt", "dbt>stg", "stg>mart"})
EXPECT = {"I01": "fraicheur", "I02": "fraicheur", "I03": "volume", "I04": "volume",
          "I05": "schema", "I06": "schema", "I07": "distribution", "I08": "distribution",
          "I09": "distribution", "I10": "lignage", "I11": "lignage", "I12": "lignage"}
NUMERIC = [i for i, s in EXPECT.items() if s in ("fraicheur", "volume", "distribution")]
SRC = pd.read_csv("data/bdef_flat.csv")

def make_batch(day, rng):
    n = max(5, int(round(N0 * WF[day % 7] * (1 + rng.normal(0, 0.05)))))
    return SRC.sample(n, random_state=int(rng.integers(1e9))).reset_index(drop=True)

def metrics(df, delay, edges):
    v = pd.to_numeric(df["valeur"], errors="coerce") if "valeur" in df else pd.Series([np.nan])
    return {"fraicheur": delay, "volume": float(len(df)), "null": float(v.isna().mean()),
            "median": float(np.log10(1 + v.abs()).mean()) if v.notna().any() else 0.0,
            "schema": tuple(df.columns) != REF_COLS, "lignage": frozenset(edges) != REF_EDGES}

def apply_incident(kind, df, day, rng, delay, edges):
    df = df.copy(); delay = delay; edges = set(edges)
    if kind == "I01": delay += rng.uniform(1440, 4320)
    elif kind == "I02": delay += 1440 * (1 + day % 2 * 0 )  # jour j ; jour j+1 géré par l'appelant
    elif kind == "I03": df = df.sample(frac=rng.uniform(0.1, 0.5), random_state=int(rng.integers(1e9)))
    elif kind == "I04": df = pd.concat([df, df], ignore_index=True)
    elif kind == "I05": df = df.rename(columns={"region": "reg"})
    elif kind == "I06": df = df.drop(columns=["feuille"])
    elif kind == "I07":
        idx = df.sample(frac=rng.uniform(0.1, 0.3), random_state=int(rng.integers(1e9))).index; df.loc[idx, "valeur"] = np.nan
    elif kind == "I08": df["valeur"] = df["valeur"] * 10
    elif kind == "I09": df["region"], df["valeur"] = df["valeur"].astype(str).values, df["region"].values
    elif kind == "I10": edges.discard("dbt>stg")
    elif kind == "I11": edges.add("stg>export_inconnu")
    elif kind == "I12": edges.discard("spark>raw.bdef_agg")
    return df, delay, edges

def floor_z(h, x, rel=0.05, absf=0.0):
    h = np.asarray(h, float); med = np.median(h); mad = np.median(np.abs(h - med))
    return (x - med) / max(1.4826 * mad, rel * abs(med), absf, 1e-9)

def det_mad(series, wd, k=3.0, window=8, absf=0.0, side="both"):
    out = []
    for i, x in enumerate(series):
        past = [series[j] for j in range(i) if wd[j] == wd[i]][-window:]
        if len(past) < 3: continue
        thr = k * 1.5 if len(past) < 8 else k
        z = floor_z(past, x, absf=absf)
        if (z > thr) if side == "up" else (abs(z) > thr): out.append(i)
    return out

def b1(series, wd, **_): return [i for i in range(1, len(series)) if abs(series[i] - series[i-1]) > 0.2 * abs(series[i-1])]
def b2(series, wd, **_):
    return [i for i in range(7, len(series)) if (lambda h: abs(series[i]-h.mean()) > 3*max(h.std(), 1e-9))(np.array(series[max(0,i-28):i]))]
def b3(series, wd, k=3.0, absf=0.0, **_):
    return [i for i in range(7, len(series)) if abs(floor_z(series[max(0,i-28):i], series[i], absf=absf)) > k]

def alerts_for(method, M, k=3.0, window=8):
    wd = [d % 7 for d in range(DAYS)]; A = set()
    kw = dict(k=k, window=window)
    specs = [("fraicheur", [m["fraicheur"] for m in M], 0.0, "up"), ("volume", [m["volume"] for m in M], 0.0, "both"),
             ("distribution", [m["null"] for m in M], 0.01, "up"), ("distribution", [m["median"] for m in M], 0.0, "both")]
    for sig, s, absf, side in specs:
        f = det_mad if method == "mad" else {"b1": b1, "b2": b2, "b3": b3}[method]
        extra = {"side": side} if method == "mad" else {}
        for i in f(s, wd, absf=absf, **kw, **extra) if method == "mad" else f(s, wd, k=k, absf=absf):
            A.add((i, sig))
    if method == "mad":
        for i, m in enumerate(M):
            if m["schema"]: A.add((i, "schema"))
            if m["lignage"]: A.add((i, "lignage"))
    return A

def run_seed(seed, inject=True):
    rng = np.random.default_rng(seed); days = sorted(rng.choice(np.arange(START_INJ, DAYS - 2), 60, replace=False))
    chosen = []
    for d in days:  # espacement >= 3 jours
        if all(abs(d - c) >= 3 for c in chosen): chosen.append(d)
        if len(chosen) == 24: break
    kinds = list(EXPECT) * 2; rng.shuffle(kinds)
    plan = dict(zip(chosen, kinds)) if inject else {}
    M = []
    for d in range(DAYS):
        df = make_batch(d, rng); delay = 360 + rng.uniform(-15, 15); edges = set(REF_EDGES)
        if d in plan: df, delay, edges = apply_incident(plan[d], df, d, rng, delay, edges)
        if (d - 1) in plan and plan[d-1] == "I02": delay += 2880  # pause du pipeline : 2e jour
        M.append(metrics(df, delay, edges))
    return plan, M

def score(plan, A, restrict=None):
    inc = {d: k for d, k in plan.items() if restrict is None or k in restrict}
    win = {(d + o) for d in plan for o in (0, 1)}
    tp = 0; delays = []
    for d, k in inc.items():
        hit = [o for o in (0, 1) if (d + o, EXPECT[k]) in A]
        if hit: tp += 1; delays.append(hit[0])
    others = [a for a in A if a[0] not in win and a[0] >= START_INJ]
    fp = len(others)
    p = tp / (tp + fp) if tp + fp else 0.0; r = tp / len(inc) if inc else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return dict(p=p, r=r, f1=f1, delay=float(np.mean(delays)) if delays else float("nan"), fp=fp)

def agg(lst):
    out = {}
    for k in lst[0]:
        v = np.array([x[k] for x in lst], float); out[k] = [float(np.nanmean(v)), float(np.nanstd(v))]
    return out

if __name__ == "__main__":
    res = {}
    for name, meth, restrict in [("MAD-5signaux (12 types)", "mad", None), ("MAD (7 types numériques)", "mad", NUMERIC),
                                 ("B1 ±20% veille", "b1", NUMERIC), ("B2 moyenne±3σ 28j", "b2", NUMERIC), ("B3 MAD simple 28j", "b3", NUMERIC)]:
        L = []
        for s in SEEDS:
            plan, M = run_seed(s); L.append(score(plan, alerts_for(meth, M), restrict))
        res[name] = agg(L)
    sens = {}
    for k in (2.5, 3.0, 3.5, 4.0):
        for w in (4, 8):
            L = []
            for s in SEEDS:
                plan, M = run_seed(s); L.append(score(plan, alerts_for("mad", M, k=k, window=w)))
            sens[f"k={k:g}, fenêtre={w} sem."] = agg(L)
    fpr = []
    for s in SEEDS:
        _, M = run_seed(s, inject=False); fpr.append(len([a for a in alerts_for("mad", M) if a[0] >= START_INJ]) / (DAYS - START_INJ) * 100)
    per_type = {}
    for t in EXPECT:
        hits = []
        for s in SEEDS:
            plan, M = run_seed(s); A = alerts_for("mad", M)
            for d, k in plan.items():
                if k == t: hits.append(any((d + o, EXPECT[k]) in A for o in (0, 1)))
        per_type[t] = [sum(hits), len(hits)]
    json.dump(dict(main=res, sensibilite=sens, fp_par_100j=[float(np.mean(fpr)), float(np.std(fpr))], par_type=per_type),
              open("evaluation/results.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1)); print("FP/100j sain:", np.mean(fpr), np.std(fpr)); print(per_type)
    print(json.dumps(sens, ensure_ascii=False)[:1500])
