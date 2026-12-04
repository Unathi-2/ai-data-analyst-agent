import os, sqlite3, tempfile
import pandas as pd
import streamlit as st
from agent import analyse

st.title("AI Data Analyst Agent")
file = st.file_uploader("Upload a CSV or SQLite database", type=["csv", "db", "sqlite"])
use_sample = st.checkbox("Use sample share price data", value=file is None)
allow_python = st.checkbox("Run generated Python (local use with trusted data only)")


def connect():
    if file and not use_sample:
        if file.name.endswith(".csv"):
            df = pd.read_csv(file)
        else:
            path = os.path.join(tempfile.mkdtemp(), "upload.db")
            with open(path, "wb") as f:
                f.write(file.getvalue())
            return sqlite3.connect(path)
    else:
        df = pd.read_csv("data/sample_prices.csv")
    con = sqlite3.connect(":memory:")
    df.to_sql("data", con, index=False)
    return con


question = st.text_input("Ask a question", "What is the average closing price per ticker?")
if st.button("Analyse"):
    try:
        with st.spinner("Analysing"):
            r = analyse(connect(), question, allow_python)
        st.write(r["answer"])
        st.code(r["plan"]["sql"], language="sql")
        st.dataframe(r["data"])
        if r["plan"].get("python"):
            st.code(r["plan"]["python"], language="python")
            if r["output"]:
                st.text(r["output"])
        c = r["plan"].get("chart") or {}
        draw = {"bar": st.bar_chart, "line": st.line_chart, "scatter": st.scatter_chart}.get(c.get("type"))
        if draw and c.get("x") in r["data"] and c.get("y") in r["data"]:
            draw(r["data"], x=c["x"], y=c["y"])
    except Exception as e:
        st.error(str(e))
