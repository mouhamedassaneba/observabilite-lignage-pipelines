#!/bin/bash
# Mesure du surcoût d'OpenLineage (10 exécutions avec / sans). À lancer APRÈS une 1re exécution réussie du DAG :
#   docker compose exec -T airflow bash -s < evaluation/overhead.sh
N=10
PG="org.postgresql:postgresql:42.7.4"
OL="io.openlineage:openlineage-spark_2.12:1.24.2"
t() { local s=$(date +%s%N); "$@" >/dev/null 2>&1; local rc=$?; local e=$(date +%s%N); awk -v s=$s -v e=$e -v rc=$rc 'BEGIN{printf "%.2f %d\n",(e-s)/1e9,rc}'; }
stats() { sort -n | awk '{a[NR]=$1} END{m=(NR%2)?a[(NR+1)/2]:(a[NR/2]+a[NR/2+1])/2; s=0; for(i=1;i<=NR;i++)s+=a[i]; printf "n=%d moyenne=%.2f s médiane=%.2f s\n",NR,s/NR,m}'; }
SPARK_OFF="spark-submit --packages $PG /opt/airflow/spark/aggregate.py"
SPARK_ON="spark-submit --packages $OL,$PG --conf spark.extraListeners=io.openlineage.spark.agent.OpenLineageSparkListener --conf spark.openlineage.transport.type=http --conf spark.openlineage.transport.url=http://marquez:5000 --conf spark.openlineage.namespace=bdef /opt/airflow/spark/aggregate.py"
cd /opt/airflow/dbt
run() { local name="$1"; shift; local f=/tmp/ovh_$name.txt; : > $f
  for i in $(seq 1 $N); do t "$@" | tee -a $f >/dev/null; done
  echo -n "$name : "; cut -d' ' -f1 $f | stats; echo "   échecs: $(awk '$2!=0' $f | wc -l)"; }
run spark_sans_OL bash -c "$SPARK_OFF"
run spark_avec_OL bash -c "$SPARK_ON"
run dbt_sans_OL bash -c "dbt run --profiles-dir ."
run dbt_avec_OL bash -c "dbt-ol run --profiles-dir ."
