"""Read only PostgreSQL source. Connect with a database user that only has SELECT rights."""
import pandas as pd
import psycopg

MAX_ROWS = 5000


class Postgres:
    dialect = "PostgreSQL"

    def __init__(self, url):
        self.url = url

    def _fetch(self, sql, params=None):
        with psycopg.connect(self.url, connect_timeout=10, options="-c statement_timeout=10000") as con:
            con.read_only = True
            with con.cursor() as cur:
                # prepare=True makes the server reject more than one statement
                cur.execute(sql, params, prepare=True)
                columns = [c.name for c in cur.description]
                frame = pd.DataFrame(cur.fetchmany(MAX_ROWS), columns=columns)
            con.rollback()
        for c in frame.columns:      # NUMERIC arrives as Decimal, which charts treat as text
            if frame[c].map(lambda v: type(v).__name__ == "Decimal").any():
                frame[c] = frame[c].astype(float)
        return frame

    def run_sql(self, sql):
        sql = sql.strip().rstrip(";")
        if not sql.lower().startswith(("select", "with")):
            raise ValueError("Only SELECT queries are allowed")
        return self._fetch(sql)

    def tables(self):
        rows = self._fetch(
            "SELECT table_schema, table_name, column_name, data_type FROM information_schema.columns "
            "WHERE table_schema NOT IN ('pg_catalog', 'information_schema') "
            "ORDER BY table_schema, table_name, ordinal_position")
        out = {}
        for schema, table, column, kind in rows.itertuples(index=False):
            out.setdefault(f'"{schema}"."{table}"', []).append(f'"{column}" {kind}')
        return dict(list(out.items())[:20])

    def schema(self):
        return "\n".join(f"{t}({', '.join(c)})" for t, c in self.tables().items())

    def sample(self, table, rows=3):
        return self._fetch(f"SELECT * FROM {table} LIMIT {int(rows)}")

    def profile(self):
        parts = [f"{t}, first 3 rows:\n{self.sample(t).to_csv(index=False)[:600]}" for t in self.tables()]
        return "\n".join(parts)[:4000]
