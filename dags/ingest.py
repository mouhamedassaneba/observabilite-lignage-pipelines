"""Charge le lot du jour (CSV aplati BDEF) dans Postgres : table raw.bdef_lot."""
import os, sys, pandas as pd
from sqlalchemy import create_engine
ds = sys.argv[1] if len(sys.argv) > 1 else "2026-01-01"
path = os.environ.get("BDEF_CSV", "/opt/airflow/data/bdef_flat.csv")
df = pd.read_csv(path)
df["lot_date"] = ds
eng = create_engine(f"postgresql+psycopg2://wh:wh@{os.environ.get('WH_HOST','warehouse')}:5432/wh")
with eng.begin() as c:
    c.exec_driver_sql("create schema if not exists raw")
df.to_sql("bdef_lot", eng, schema="raw", if_exists="replace", index=False)
print(f"{len(df)} lignes chargées pour {ds}")
