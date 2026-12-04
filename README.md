# AI Data Analyst Agent

Upload a CSV or SQLite database, ask a question in plain English, and get SQL, Python analysis, a chart and a written answer.

## How it works
Question, plan (LLM), read only SQL (retries on failure), optional Python, chart, interpretation.

## Run
```bash
pip install -r requirements.txt
export LLM_API_KEY="LLM_API_KEY"
export LLM_MODEL="model id"        # pick a current model listed in the Groq console
streamlit run app.py
```
Test without a key: `python -m pytest`

Works in GitHub Codespaces, so no powerful laptop is needed.

## Limitations
* Sample data is simulated, not real market data.
* Generated Python runs in a separate process but is not sandboxed. Keep it off on public deployments.
* Table schema and query results are sent to the LLM provider, so avoid sensitive data.
* LLM answers can be wrong, check the SQL and numbers.
