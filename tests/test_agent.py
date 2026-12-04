import sqlite3
import pandas as pd
import pytest
from agent import analyse, run_sql


def db():
    con = sqlite3.connect(":memory:")
    pd.read_csv("data/sample_prices.csv").to_sql("data", con, index=False)
    return con


def test_writes_are_blocked():
    with pytest.raises(Exception):
        run_sql(db(), "DELETE FROM data")


def test_retry_and_python():
    replies = iter(['{"sql":"SELECT nope FROM data"}',
                    '{"sql":"SELECT ticker, AVG(close) a FROM data GROUP BY ticker","python":"print(len(df))"}',
                    "done"])
    r = analyse(db(), "q", True, ask=lambda m: next(replies))
    assert len(r["data"]) == 3 and r["output"].strip() == "3" and r["answer"] == "done"
