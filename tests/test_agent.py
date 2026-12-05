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


def test_follow_up_history_is_sent():
    seen = []
    def fake(messages):
        seen.append([m["content"] for m in messages])
        return '{"sql":"SELECT ticker FROM data LIMIT 1"}' if len(seen) == 1 else "ok"
    analyse(db(), "and only AAA?", ask=fake, history=[("avg close?", "SELECT 1")])
    assert "avg close?" in seen[0] and seen[0][-1] == "and only AAA?"


def test_greeting_needs_no_sql():
    r = analyse(db(), "hi", ask=lambda m: '{"reply":"Hello"}')
    assert r["answer"] == "Hello" and r["data"].empty


def test_model_sees_real_values():
    seen = []
    def fake(messages):
        seen.append(messages[0]["content"])
        return '{"reply":"ok"}'
    analyse(db(), "what is in here", ask=fake)
    assert "AAA" in seen[0] and "2025-01-01" in seen[0]
