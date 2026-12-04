"""Core agent: plan, query, analyse, chart, interpret."""
import json, os, sqlite3, subprocess, sys, tempfile
import pandas as pd
import requests

API_URL = os.getenv("LLM_API_URL", "https://api.groq.com/openai/v1/chat/completions")


def llm(messages):
    key, model = os.getenv("LLM_API_KEY"), os.getenv("LLM_MODEL")
    if not key or not model:
        raise RuntimeError("Set LLM_API_KEY and LLM_MODEL first (see README).")
    r = requests.post(API_URL, headers={"Authorization": f"Bearer {key}"},
                      json={"model": model, "messages": messages, "temperature": 0}, timeout=60)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def parse_json(text):
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < 0:
        raise ValueError("No JSON object in model reply")
    return json.loads(text[start:end + 1])


def schema(con):
    out = []
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
        cols = [f"{c[1]} {c[2]}" for c in con.execute(f'PRAGMA table_info("{t}")')]
        out.append(f"{t}({', '.join(cols)})")
    return "\n".join(out)


def run_sql(con, sql):
    """Run a single read-only query."""
    def allow(action, *_):
        ok = (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION)
        return sqlite3.SQLITE_OK if action in ok else sqlite3.SQLITE_DENY
    con.set_authorizer(allow)
    try:
        return pd.read_sql_query(sql, con)
    finally:
        con.set_authorizer(lambda *_: sqlite3.SQLITE_OK)


def run_python(code, df):
    """Run generated code in a separate process with a timeout. Not a security sandbox."""
    with tempfile.TemporaryDirectory() as d:
        df.to_csv(os.path.join(d, "result.csv"), index=False)
        script = "import pandas as pd, numpy as np\ndf = pd.read_csv('result.csv')\n" + code
        env = {k: v for k, v in os.environ.items() if k != "LLM_API_KEY"}
        p = subprocess.run([sys.executable, "-c", script], cwd=d, env=env,
                           capture_output=True, text=True, timeout=20)
        return p.stdout if p.returncode == 0 else p.stderr


PLAN = """You are a data analyst. SQLite schema:
{schema}
Reply with JSON only: {{"sql": "one SELECT query", "python": "optional pandas code on df (the SQL result) that prints findings",
"chart": {{"type": "bar|line|scatter|histogram|none", "x": "column", "y": "column", "color": "optional column"}}}}"""


def analyse(con, question, allow_python=False, ask=llm, retries=2, history=()):
    messages = [{"role": "system", "content": PLAN.format(schema=schema(con))}]
    for past_question, past_sql in list(history)[-3:]:   # recent turns, for follow ups
        messages += [{"role": "user", "content": past_question},
                     {"role": "assistant", "content": json.dumps({"sql": past_sql})}]
    messages.append({"role": "user", "content": question})
    for attempt in range(retries + 1):
        reply = ask(messages)
        try:
            plan = parse_json(reply)
            data = run_sql(con, plan["sql"])
            break
        except Exception as e:
            if attempt == retries:
                raise
            messages += [{"role": "assistant", "content": reply},
                         {"role": "user", "content": f"That failed: {e}. Return corrected JSON."}]
    output = run_python(plan["python"], data) if allow_python and plan.get("python") else ""
    summary = ask([{"role": "user", "content":
        f"Question: {question}\nResult (first 30 of {len(data)} rows):\n{data.head(30).to_csv(index=False)}\n"
        f"Python output:\n{output[:3000]}\nAnswer briefly using only these numbers. State any limits."}])
    return {"plan": plan, "data": data, "output": output, "answer": summary}
