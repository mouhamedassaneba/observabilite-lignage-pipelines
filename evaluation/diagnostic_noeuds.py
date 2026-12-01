"""Mesure objective QR2/H2 : nombre de noeuds à inspecter pour trouver la cause racine,
sans lignage / avec lignage par tables / avec lignage par colonnes, sur une topologie de référence."""
import random, json, statistics as st
E = [("F1","A1"),("F2","A2"),("F3","A3"),("A1","R1"),("A2","R2"),("A3","R3"),("R1","S1"),("R2","S1"),("S1","C1"),
     ("R3","S2"),("S2","C2"),("C1","G1"),("C1","G2"),("C2","G3"),("C2","G4"),("G1","N1"),("G2","N1"),("G3","N2"),
     ("G4","N2"),("N1","I1"),("N2","I2"),("I1","M1"),("I1","M2"),("I2","M2"),("I2","M3")]
# (cause racine, profondeur) d'après le Tableau II.5 du Chapitre II
INC = {"I01":("A1",1),"I02":("A2",3),"I03":("F1",2),"I04":("S1",3),"I05":("F2",3),"I06":("F1",4),
       "I07":("S2",3),"I08":("F3",4),"I09":("F2",2),"I10":("G1",1),"I11":("I1",1),"I12":("S2",3)}
nodes = sorted({n for e in E for n in e}); par = {n: [] for n in nodes}; chi = {n: [] for n in nodes}
for a, b in E: par[b].append(a); chi[a].append(b)
DBT = {n for n in nodes if n[0] in "GNIM"}  # modèles dbt (préparation, intermédiaire, marts)
def desc_at(c, d):
    lvl = {c}
    for _ in range(d): lvl = {x for n in lvl for x in chi[n]}
    return sorted(lvl)
def anc(n, seen=None):
    seen = seen if seen is not None else set()
    for p in par[n]:
        if p not in seen: seen.add(p); anc(p, seen)
    return seen
def sans_lignage(alert, cause, rng):
    visited = []; cur = alert
    while cur in DBT and cause not in visited:      # dépendances dbt (ref) visibles
        ps = [p for p in par[cur] if p in DBT and p not in visited]
        if not ps: break
        p = rng.choice(ps); visited.append(p); cur = p
        if p == cause: return len(visited)
    rest = [n for n in nodes if n not in visited and n != alert]; rng.shuffle(rest)   # sinon : tout inspecter au hasard
    for n in rest:
        visited.append(n)
        if n == cause: return len(visited)
def lignage_tables(alert, cause, rng):
    visited = set(); front = list(par[alert]); k = 0
    while front:
        n = rng.choice(front); front.remove(n); visited.add(n); k += 1
        if n == cause: return k
        front += [p for p in par[n] if p not in visited and p not in front]
def lignage_colonnes(alert, cause, rng):
    k = 0; path_len = None
    # seuls les parents qui portent la colonne atteinte sont suivis : chemin direct jusqu'à la cause
    from collections import deque
    q = deque([(alert, 0)])
    while q:
        n, dist = q.popleft()
        if n == cause: return dist
        for p in par[n]:
            if cause in anc(n) | {p} and (p == cause or cause in anc(p)): q.append((p, dist + 1))
def run(trials=2000, seed=0):
    rng = random.Random(seed); res = {}
    for i, (cause, d) in INC.items():
        alert = desc_at(cause, d)[0]
        a = [sans_lignage(alert, cause, rng) for _ in range(trials)]
        b = [lignage_tables(alert, cause, rng) for _ in range(trials)]
        c = lignage_colonnes(alert, cause, rng)
        res[i] = dict(alerte=alert, cause=cause, profondeur=d, sans=st.mean(a), tables=st.mean(b), colonnes=c)
    return res
if __name__ == "__main__":
    r = run(); med = lambda k: st.median([v[k] for v in r.values()])
    out = dict(par_incident=r, mediane={k: med(k) for k in ("sans", "tables", "colonnes")}, noeuds=len(nodes))
    out["reduction_tables_pct"] = 100 * (1 - out["mediane"]["tables"] / out["mediane"]["sans"])
    out["reduction_colonnes_pct"] = 100 * (1 - out["mediane"]["colonnes"] / out["mediane"]["sans"])
    json.dump(out, open("diagnostic_noeuds.json", "w"), ensure_ascii=False, indent=1)
    for i, v in r.items(): print(i, v["alerte"], v["cause"], round(v["sans"], 1), round(v["tables"], 1), v["colonnes"])
    print(out["mediane"], round(out["reduction_tables_pct"], 1), round(out["reduction_colonnes_pct"], 1), out["noeuds"])
