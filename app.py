import os
import streamlit as st
from agent import analyse
from charts import make_chart
from dashboard import show_dashboard
from data_sources import build_database
from history import dump, load
from reports import pdf_report, word_report

MAX_QUESTIONS = 15          # per browser session
MAX_BYTES = 5_000_000       # all uploads together

st.set_page_config(page_title="AI Data Analyst Agent", layout="wide")
try:                        # hosted deployments keep settings in Streamlit secrets
    for name in ("LLM_API_KEY", "LLM_MODEL", "ALLOW_PYTHON", "ANALYST_DB_URL"):
        if name in st.secrets:
            os.environ[name] = str(st.secrets[name])
except FileNotFoundError:
    pass

state = st.session_state
state.setdefault("turns", [])
state.setdefault("asked", 0)

st.title("AI Data Analyst Agent")
with st.sidebar:
    choices = ["Files or sample data"] + (["PostgreSQL"] if os.getenv("ANALYST_DB_URL") else [])
    kind = st.radio("Data source", choices)
    files = st.file_uploader("Upload CSV, Excel or SQLite files (5 MB total)",
                             type=["csv", "xlsx", "db", "sqlite"], accept_multiple_files=True)
    allow_python = os.getenv("ALLOW_PYTHON") == "1" and st.checkbox("Run generated Python")
    st.caption(f"Questions used: {state.asked}/{MAX_QUESTIONS}. Do not upload private data.")

source = kind + "".join(sorted(f.file_id for f in files))
if state.get("source") != source:
    if "source" in state:
        state.turns = []
    state.source = source

try:
    if kind == "PostgreSQL":
        from postgres import Postgres
        con = Postgres(os.environ["ANALYST_DB_URL"])
        names = list(con.tables())
        get_table = lambda n: con.sample(n, 5000)
    else:
        if sum(f.size for f in files) > MAX_BYTES:
            raise ValueError("The files are larger than 5 MB in total")
        if files:
            inputs = [(f.name, f.getvalue()) for f in files]
        else:
            with open("data/sample_prices.csv", "rb") as f:
                inputs = [("data.csv", f.read())]
        con, tables = build_database(inputs)
        names = list(tables)
        get_table = tables.__getitem__
except Exception as e:
    print(repr(e))
    st.error(str(e) if isinstance(e, ValueError) else "The data source could not be opened.")
    st.stop()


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


view = st.radio("View", ["Chat", "Dashboard"], horizontal=True, label_visibility="collapsed")

if view == "Dashboard":
    if names:
        table = st.selectbox("Table", names)
        if kind == "PostgreSQL":
            st.caption("Figures are based on at most the first 5,000 rows.")
        show_dashboard(get_table(table))
    else:
        st.info("No tables found.")
else:
    st.caption("Tables: " + ", ".join(names))
    if not state.turns:
        st.info("Try: what is in this data?  or  show me price over time")
    for i, turn in enumerate(state.turns):
        show(i, turn)
    question = st.chat_input("Ask about the data", max_chars=500)
    if question:
        if state.asked >= MAX_QUESTIONS:
            st.error("Question limit reached for this session.")
        else:
            state.asked += 1
            try:
                with st.spinner("Analysing"):
                    past = [(t["question"], t["plan"]["sql"] or t["answer"]) for t in state.turns]
                    result = analyse(con, question, allow_python, history=past)
                state.turns.append({"question": question, **result})
                st.rerun()
            except Exception as e:
                print(repr(e))
                st.error("The free usage limit was reached, try again shortly." if "429" in str(e)
                         else "The question could not be answered. Try rephrasing it.")

with st.sidebar:
    st.subheader("Chat history")
    saved = st.file_uploader("Restore a saved chat", type=["json"])
    if saved and state.get("restored") != saved.file_id:
        try:
            state.turns = load(saved.getvalue().decode())
            state.restored = saved.file_id
            st.rerun()
        except (ValueError, KeyError, TypeError):
            st.error("This is not a valid saved chat.")
    if state.turns:
        st.download_button("Save chat", dump(state.turns), "chat.json")
        if st.button("Prepare reports"):
            state.reports = (len(state.turns), word_report(state.turns), pdf_report(state.turns))
        if state.get("reports") and state.reports[0] == len(state.turns):
            st.download_button("Word report", state.reports[1], "report.docx")
            st.download_button("PDF report", state.reports[2], "report.pdf")
        if st.button("Clear chat"):
            state.turns, state.reports = [], None
            st.rerun()
