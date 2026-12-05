import os, sqlite3, tempfile
import pandas as pd
import streamlit as st
from agent import analyse
from charts import make_chart, make_report

MAX_QUESTIONS = 15          # per browser session
MAX_BYTES = 5_000_000

st.set_page_config(page_title="AI Data Analyst Agent", layout="wide")
try:                        # hosted deployments keep the key in Streamlit secrets
    for name in ("LLM_API_KEY", "LLM_MODEL", "ALLOW_PYTHON"):
        if name in st.secrets:
            os.environ[name] = str(st.secrets[name])
except FileNotFoundError:
    pass

state = st.session_state
state.setdefault("turns", [])
state.setdefault("asked", 0)

st.title("AI Data Analyst Agent")
with st.sidebar:
    file = st.file_uploader("Upload a CSV or SQLite database (max 5 MB)", type=["csv", "db", "sqlite"])
    # Generated Python is only offered when the owner switches it on, never on a public demo
    allow_python = os.getenv("ALLOW_PYTHON") == "1" and st.checkbox("Run generated Python")
    st.caption(f"Questions used: {state.asked}/{MAX_QUESTIONS}. Do not upload private data.")
    if st.button("Clear chat"):
        state.turns = []
        st.rerun()

source = file.file_id if file else "sample"
if state.get("source") != source:
    state.source, state.turns = source, []


def connect():
    if file and not file.name.endswith(".csv"):
        path = os.path.join(tempfile.mkdtemp(), "upload.db")
        with open(path, "wb") as f:
            f.write(file.getvalue())
        return sqlite3.connect(path)
    if file:
        file.seek(0)
    df = pd.read_csv(file if file else "data/sample_prices.csv")
    con = sqlite3.connect(":memory:")
    df.to_sql("data", con, index=False)
    return con


def show(i, turn):
    st.chat_message("user").write(turn["question"])
    with st.chat_message("assistant"):
        st.write(turn["answer"])
        if not turn["plan"]["sql"]:
            return
        figure = make_chart(turn["plan"].get("chart") or {}, turn["data"])
        if figure:
            st.plotly_chart(figure, key=f"chart{i}")
        with st.expander("SQL, data and Python"):
            st.code(turn["plan"]["sql"], language="sql")
            st.dataframe(turn["data"])
            if turn["output"]:
                st.text(turn["output"])
            st.download_button("Download data", turn["data"].to_csv(index=False), "result.csv", key=f"csv{i}")


if not state.turns:
    st.info("Sample share price data is simulated. Try: Show the closing price over time for each ticker.")
for i, turn in enumerate(state.turns):
    show(i, turn)

question = st.chat_input("Ask about the data", max_chars=500)
if question:
    if file and file.size > MAX_BYTES:
        st.error("The file is larger than 5 MB.")
    elif state.asked >= MAX_QUESTIONS:
        st.error("Question limit reached for this session.")
    else:
        state.asked += 1
        try:
            with st.spinner("Analysing"):
                history = [(t["question"], t["plan"]["sql"] or t["answer"]) for t in state.turns]
                result = analyse(connect(), question, allow_python, history=history)
            state.turns.append({"question": question, **result})
            st.rerun()
        except Exception as e:
            st.error("The question could not be answered. " +
                     ("The free usage limit was reached, try again shortly." if "429" in str(e) else "Try rephrasing it."))
            print(repr(e))

if state.turns:
    st.sidebar.download_button("Download report", make_report(state.turns), "report.md")
