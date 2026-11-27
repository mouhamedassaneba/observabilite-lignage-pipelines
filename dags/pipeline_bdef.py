"""DAG : CSV BDEF (ANSD) -> Postgres (raw) -> Spark (agrégation) -> dbt (modèles).
Les événements OpenLineage sont émis par Airflow (provider), Spark (agent) et dbt (dbt-ol)."""
from datetime import datetime
from airflow import DAG
from airflow.operators.bash import BashOperator

SPARK_PKG = "io.openlineage:openlineage-spark_2.12:1.24.2,org.postgresql:postgresql:42.7.4"
SPARK_CMD = (
    "spark-submit --packages " + SPARK_PKG + " "
    "--conf spark.extraListeners=io.openlineage.spark.agent.OpenLineageSparkListener "
    "--conf spark.openlineage.transport.type=http "
    "--conf spark.openlineage.transport.url=http://marquez:5000 "
    "--conf spark.openlineage.namespace=bdef "
    "/opt/airflow/spark/aggregate.py"
)
with DAG("pipeline_bdef", start_date=datetime(2026, 1, 1), schedule="@daily", catchup=False) as dag:
    ingest = BashOperator(task_id="ingest_csv", bash_command="python /opt/airflow/dags/ingest.py {{ ds }}")
    spark = BashOperator(task_id="spark_aggregate", bash_command=SPARK_CMD)
    dbt = BashOperator(
        task_id="dbt_run",
        bash_command="cd /opt/airflow/dbt && dbt-ol run --profiles-dir . && dbt-ol test --profiles-dir .",
    )
    ingest >> spark >> dbt
