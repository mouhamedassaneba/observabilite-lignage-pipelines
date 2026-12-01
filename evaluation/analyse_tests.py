"""Calcule H2 et H3 à partir de resultats_tests.csv
Colonnes : participant,groupe,incident,condition,temps_s,noeuds,correct   (condition = C0 ou C1)
Usage : python analyse_tests.py resultats_tests.csv"""
import csv, sys, statistics as st
rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
for r in rows: r["temps_s"] = float(r["temps_s"]); r["noeuds"] = float(r["noeuds"])
parts = sorted({r["participant"] for r in rows})
def med(p, c, k):
    v = [r[k] for r in rows if r["participant"] == p and r["condition"] == c]
    return st.median(v) if v else None
pairs = [(p, med(p, "C0", "temps_s"), med(p, "C1", "temps_s"), med(p, "C0", "noeuds"), med(p, "C1", "noeuds")) for p in parts]
pairs = [x for x in pairs if None not in x[1:]]
def rapport(i0, i1, nom, unite):
    a = [x[i0] for x in pairs]; b = [x[i1] for x in pairs]
    m0, m1 = st.median(a), st.median(b)
    print(f"{nom} : médiane C0 = {m0:.1f} {unite} ; C1 = {m1:.1f} {unite} ; réduction = {100*(1-m1/m0):.1f} %  (n = {len(pairs)} participants)")
    try:
        from scipy.stats import wilcoxon
        if len(pairs) >= 5 and any(x != y for x, y in zip(a, b)): print("   Wilcoxon apparié : p =", round(wilcoxon(a, b).pvalue, 4))
        else: print("   Wilcoxon non calculé (effectif trop faible)")
    except ImportError: print("   (pip install scipy pour le test de Wilcoxon)")
rapport(1, 2, "Temps de diagnostic (H3, seuil 30 %)", "s")
rapport(3, 4, "Nœuds inspectés (H2, seuil 50 %)", "nœuds")
ok = [r for r in rows if r.get("correct", "").upper().startswith("O")]
print(f"Réponses correctes : {len(ok)}/{len(rows)}")
