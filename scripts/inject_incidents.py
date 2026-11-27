"""Injecte des incidents (catalogue I01-I12, extrait) dans un DataFrame de lot quotidien."""
import numpy as np, pandas as pd
def i01_volume_drop(df, frac=0.5, seed=0):
    return df.sample(frac=1 - frac, random_state=seed)
def i02_null_column(df, col, frac=0.3, seed=0):
    d = df.copy(); idx = d.sample(frac=frac, random_state=seed).index; d.loc[idx, col] = np.nan; return d
def i03_duplicates(df, frac=0.2, seed=0):
    return pd.concat([df, df.sample(frac=frac, random_state=seed)], ignore_index=True)
def i04_scale_shift(df, col, factor=10):
    d = df.copy(); d[col] = d[col] * factor; return d
INCIDENTS = {"I01": i01_volume_drop, "I02": i02_null_column, "I03": i03_duplicates, "I04": i04_scale_shift}
