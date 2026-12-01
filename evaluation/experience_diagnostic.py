"""Expérience automatique de diagnostic sur Marquez (QR2, H2/H3 version automatique).
1) charge la topologie de référence (24 nœuds, 25 arêtes) dans Marquez via des événements OpenLineage ;
2) pour chacun des 12 incidents, un agent SANS lignage (inspecte les nœuds dans un ordre aléatoire)
   et un agent AVEC lignage (interroge l'API de lignage de Marquez et remonte l'amont) cherchent la cause racine ;
3) on mesure nœuds inspectés et temps (chaque inspection = 1 appel à l'API Marquez), 20 répétitions.
Usage : python experience_diagnostic.py http://localhost:5000        (Marquez lancé)
        python experience_diagnostic.py --dry                          (test local sans Marquez)"""
import sys, json, time, random, uuid, statistics as st, urllib.request, urllib.parse
from datetime import datetime, timezone
E = [("F1","A1"),("F2","A2"),("F3","A3"),("A1","R1"),("A2","R2"),("A3","R3"),("R1","S1"),("R2","S1"),("S1","C1"),
     ("R3","S2"),("S2","C2"),("C1","G1"),("C1","G2"),("C2","G3"),("C2","G4"),("G1","N1"),("G2","N1"),("G3","N2"),
     ("G4","N2"),("N1","I1"),("N2","I2"),("I1","M1"),("I1","M2"),("I2","M2"),("I2","M3")]
INC = {"I01":("A1",1),"I02":("A2",3),"I03":("F1",2),"I04":("S1",3),"I05":("F2",3),"I06":("F1",4),
       "I07":("S2",3),"I08":("F3",4),"I09":("F2",2),"I10":("G1",1),"I11":("I1",1),"I12":("S2",3)}
NS = "topo_ref"; REPS = 20
NODES = sorted({n for e in E for n in e}); PAR = {n: [] for n in NODES}; CHI = {n: [] for n in NODES}
for a, b in E: PAR[b].append(a); CHI[a].append(b)
def alert_node(cause, d):
    lvl = {cause}
    for _ in range(d): lvl = {x for n in lvl for x in CHI[n]}
    return sorted(lvl)[0]
class Marquez:
    def __init__(s, url): s.url = url.rstrip("/")
    def _req(s, path, data=None):
        r = urllib.request.Request(s.url + path, data=json.dumps(data).encode() if data else None,
                                   headers={"Content-Type": "application/json"}, method="POST" if data else "GET")
        with urllib.request.urlopen(r, timeout=30) as f: body = f.read(); return json.loads(body) if body else {}
    def load(s):
        for i, (a, b) in enumerate(E):
            ev = {"eventType": "COMPLETE", "eventTime": datetime.now(timezone.utc).isoformat(),
                  "run": {"runId": str(uuid.uuid4())}, "job": {"namespace": NS, "name": f"job_{a}_{b}"},
                  "inputs": [{"namespace": NS, "name": a}], "outputs": [{"namespace": NS, "name": b}],
                  "producer": "https://github.com/mouhamedassaneba/observabilite-lignage-pipelines", "schemaURL": "https://openlineage.io/spec/1-0-5/OpenLineage.json#/definitions/RunEvent"}
            s._req("/api/v1/lineage", ev)
    def inspect(s, node): return s._req(f"/api/v1/namespaces/{NS}/datasets/{urllib.parse.quote(node, safe='')}")
    def upstream(s, node):
        g = s._req("/api/v1/lineage?nodeId=" + urllib.parse.quote(f"dataset:{NS}:{node}", safe="") + "&depth=10")["graph"]
        by = {n["id"]: n for n in g}; out = {}
        for n in g:
            if n["type"] == "JOB":
                ins = [e["origin"].split(":")[-1] for e in n["inEdges"]]; outs = [e["destination"].split(":")[-1] for e in n["outEdges"]]
                for o in outs: out.setdefault(o, set()).update(ins)
        return out   # parents[node] = ensemble des parents (d'après le lignage de Marquez)
class Dry:
    def load(s): pass
    def inspect(s, node): return {}
    def upstream(s, node): return {n: set(PAR[n]) for n in NODES}
def agent_sans(mq, alert, cause, rng):
    order = [n for n in NODES if n != alert]; rng.shuffle(order); k = 0
    for n in order:
        mq.inspect(n); k += 1
        if n == cause: return k
def agent_avec(mq, alert, cause, rng):
    par = mq.upstream(alert); k = 0; seen = set(); front = list(par.get(alert, []))
    while front:
        n = front.pop(0)
        if n in seen: continue
        seen.add(n); mq.inspect(n); k += 1
        if n == cause: return k
        front += sorted(par.get(n, []))
def main():
    dry = "--dry" in sys.argv; mq = Dry() if dry else Marquez(sys.argv[1])
    if not dry: mq.load(); time.sleep(3)
    rng = random.Random(0); res = {}
    for inc, (cause, d) in INC.items():
        al = alert_node(cause, d); r = {"sans": [], "avec": []}
        for _ in range(REPS):
            for nom, ag in (("sans", agent_sans), ("avec", agent_avec)):
                t = time.perf_counter(); k = ag(mq, al, cause, rng); r[nom].append((k, time.perf_counter() - t))
        res[inc] = dict(alerte=al, cause=cause, profondeur=d,
            **{f"{n}_noeuds": st.mean(x[0] for x in r[n]) for n in r}, **{f"{n}_ms": 1000 * st.mean(x[1] for x in r[n]) for n in r})
    med = lambda k: st.median(v[k] for v in res.values())
    out = dict(par_incident=res, mediane={k: med(k) for k in ("sans_noeuds", "avec_noeuds", "sans_ms", "avec_ms")}, reps=REPS, mode="dry" if dry else "marquez")
    out["reduction_noeuds_pct"] = 100 * (1 - out["mediane"]["avec_noeuds"] / out["mediane"]["sans_noeuds"])
    out["reduction_temps_pct"] = 100 * (1 - out["mediane"]["avec_ms"] / out["mediane"]["sans_ms"])
    json.dump(out, open("experience_diagnostic.json", "w"), ensure_ascii=False, indent=1)
    for i, v in res.items(): print(i, v["alerte"], v["cause"], round(v["sans_noeuds"], 1), round(v["avec_noeuds"], 1), round(v["sans_ms"], 2), round(v["avec_ms"], 2))
    print(out["mediane"], f"réduction nœuds {out['reduction_noeuds_pct']:.1f} %, temps {out['reduction_temps_pct']:.1f} %")
main()
