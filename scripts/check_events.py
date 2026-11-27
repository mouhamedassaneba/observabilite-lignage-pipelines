"""Vérifie que les événements OpenLineage sont bien arrivés dans Marquez (API REST).
Usage : python scripts/check_events.py [http://localhost:5000] [namespace]"""
import sys, requests
base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5000"
ns = sys.argv[2] if len(sys.argv) > 2 else "bdef"
def jobs(base, ns):
    r = requests.get(f"{base}/api/v1/namespaces/{ns}/jobs", timeout=10); r.raise_for_status()
    return [j["name"] for j in r.json().get("jobs", [])]
def check(names):
    need = {"airflow": "pipeline_bdef", "spark": "bdef_aggregate", "dbt": "stg_bdef_agg"}
    return {k: any(v in n for n in names) for k, v in need.items()}
if __name__ == "__main__":
    names = jobs(base, ns)
    print(f"{len(names)} jobs dans le namespace '{ns}'")
    res = check(names)
    for k, ok in res.items(): print(("OK  " if ok else "MANQUE ") + k)
    sys.exit(0 if all(res.values()) else 1)
