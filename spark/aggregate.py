"""Job Spark : agrège raw.bdef_lot par région et écrit raw.bdef_agg (lu via JDBC)."""
import os
from pyspark.sql import SparkSession, functions as F
host = os.environ.get("WH_HOST", "warehouse")
url = f"jdbc:postgresql://{host}:5432/wh"
props = {"user": "wh", "password": "wh", "driver": "org.postgresql.Driver"}
spark = SparkSession.builder.appName("bdef_aggregate").getOrCreate()
df = spark.read.jdbc(url, "raw.bdef_lot", properties=props)
agg = df.groupBy("region", "lot_date").agg(F.count("*").alias("n"), F.sum("valeur").alias("total"))
# truncate=true : vide la table au lieu de la supprimer (les vues dbt en dépendent)
agg.write.mode("overwrite").option("truncate", "true").jdbc(url, "raw.bdef_agg", properties=props)
spark.stop()
