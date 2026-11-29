# Prototype — Observabilité et lignage des pipelines de données

Mémoire M2 IA (DIT) — Mouhamed Assane BA. Pile : Airflow + dbt Core + Spark → OpenLineage → Marquez.

## Lancer (3 commandes)
1. Le fichier `data/bdef_flat.csv` est déjà fourni (généré depuis le BDEF 2023 ; sinon : `python scripts/make_flat_csv.py BDEF.xlsx data/bdef_flat.csv`).
2. `docker compose up -d --build`  (Airflow : http://localhost:8080, Marquez : http://localhost:3000)
3. Dans Airflow, activer puis lancer le DAG `pipeline_bdef` (mot de passe admin affiché dans `docker compose logs airflow`).

## Vérifier que les événements arrivent dans Marquez
`python scripts/check_events.py http://localhost:5000 bdef` → affiche OK pour airflow, spark, dbt.

## Tests locaux (sans Docker)
`pip install -r requirements-dev.txt && pytest -q tests`

## Contenu
- `dags/` DAG Airflow (ingest → Spark → dbt-ol) · `spark/aggregate.py` · `dbt/` modèles et tests
- `detector/mad.py` détecteur MAD (k=3, fenêtre 8 semaines, démarrage à froid 3 phases)
- `scripts/inject_incidents.py` incidents I01–I04 (extrait du catalogue)

## Statut

Le prototype a été exécuté de bout en bout sur Windows avec Docker Desktop : le DAG Airflow `pipeline_bdef` (ingestion, Spark, dbt) s'exécute avec succès, et les événements OpenLineage arrivent dans Marquez (namespace `bdef`). Les parties Python (détecteur, injecteur, vérificateur) sont couvertes par des tests (`pytest -q tests`).
