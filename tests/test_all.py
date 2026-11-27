import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np, pandas as pd
from detector.mad import detect, robust_z
from scripts.inject_incidents import INCIDENTS
from scripts.check_events import check

def test_mad_detects_spike():
    rng = np.random.default_rng(1)
    s = list(100 + rng.normal(0, 2, 70)); s[65] = 300
    wd = [i % 7 for i in range(70)]
    assert 65 in detect(s, wd)
def test_mad_quiet():
    rng = np.random.default_rng(2)
    s = list(100 + rng.normal(0, 2, 70)); wd = [i % 7 for i in range(70)]
    assert len(detect(s, wd)) <= 0.1 * len(s)
def test_cold_start():
    assert detect([1, 1000], [0, 0]) == []
def test_incidents():
    df = pd.DataFrame({"a": range(100), "v": np.ones(100)})
    assert len(INCIDENTS["I01"](df)) == 50
    assert INCIDENTS["I02"](df, "v")["v"].isna().sum() == 30
    assert len(INCIDENTS["I03"](df)) == 120
    assert INCIDENTS["I04"](df, "v")["v"].iloc[0] == 10
def test_check():
    assert all(check(["pipeline_bdef.ingest_csv", "bdef_aggregate", "stg_bdef_agg"]).values())
    assert not check(["x"])["spark"]
