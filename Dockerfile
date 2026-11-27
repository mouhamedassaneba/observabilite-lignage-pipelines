FROM apache/airflow:2.10.5-python3.11
USER root
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless && rm -rf /var/lib/apt/lists/*
USER airflow
# dbt dans un environnement séparé pour éviter les conflits de versions avec Airflow
RUN python -m venv /home/airflow/dbt_venv \
 && /home/airflow/dbt_venv/bin/pip install --no-cache-dir dbt-core dbt-postgres openlineage-dbt \
 && mkdir -p /home/airflow/.local/bin \
 && ln -sf /home/airflow/dbt_venv/bin/dbt /home/airflow/.local/bin/dbt \
 && ln -sf /home/airflow/dbt_venv/bin/dbt-ol /home/airflow/.local/bin/dbt-ol
RUN pip install --no-cache-dir pyspark==3.5.3 psycopg2-binary
