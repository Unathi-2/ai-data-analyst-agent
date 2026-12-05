import io
import pandas as pd
from agent import run_sql
from data_sources import build_database
from history import dump, load
from reports import pdf_report, word_report


def excel():
    out = io.BytesIO()
    with pd.ExcelWriter(out) as w:
        pd.DataFrame({"ticker": ["AAA"], "sector": ["Mining"]}).to_excel(w, sheet_name="Companies", index=False)
    return out.getvalue()


def turn():
    return {"question": "price <by> day?", "answer": "Up & down", "output": "",
            "plan": {"sql": "SELECT 1", "chart": {"type": "line", "x": "date", "y": "close"}},
            "data": pd.DataFrame({"date": ["2025-01-01", "2025-01-02"], "close": [1.0, 2.0]})}


def test_excel_and_csv_can_be_joined():
    con, tables = build_database([("book.xlsx", excel()), ("prices.csv", b"ticker,close\nAAA,5\n")])
    assert set(tables) == {"book", "prices"}
    r = run_sql(con, "SELECT sector, close FROM book JOIN prices USING (ticker)")
    assert r.iloc[0].tolist() == ["Mining", 5]


def test_duplicate_file_names():
    _, tables = build_database([("a.csv", b"x\n1\n"), ("a.csv", b"x\n2\n")])
    assert set(tables) == {"a", "a_2"}


def test_reports():
    assert pdf_report([turn()]).startswith(b"%PDF")
    assert word_report([turn()]).startswith(b"PK")


def test_history_round_trip():
    back = load(dump([turn()]))[0]
    assert back["answer"] == "Up & down"
    pd.testing.assert_frame_equal(back["data"], turn()["data"], check_dtype=False)
