"""Load CSV, Excel and SQLite files into one in memory database so tables can be joined."""
import io, os, re, sqlite3, tempfile
import pandas as pd

MAX_ROWS = 200_000


def table_name(text, taken):
    base = re.sub(r"\W+", "_", text.lower()).strip("_") or "data"
    if base[0].isdigit() or base.startswith("sqlite"):
        base = "t_" + base
    name, n = base, 2
    while name in taken:
        name, n = f"{base}_{n}", n + 1
    return name


def read_tables(filename, content):
    """Return a list of (suggested name, DataFrame) from one file."""
    stem, ext = os.path.splitext(filename)
    ext = ext.lower()
    if ext == ".csv":
        return [(stem, pd.read_csv(io.BytesIO(content)))]
    if ext == ".xlsx":
        sheets = pd.read_excel(io.BytesIO(content), sheet_name=None)
        return [(stem if len(sheets) == 1 else f"{stem}_{s}", df) for s, df in sheets.items() if not df.empty]
    if ext in (".db", ".sqlite"):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "upload.db")
            with open(path, "wb") as f:
                f.write(content)
            con = sqlite3.connect(path)
            try:
                names = [r[0] for r in con.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
                quoted = {n: n.replace('"', '""') for n in names}
                return [(n, pd.read_sql_query(f'SELECT * FROM "{quoted[n]}"', con)) for n in names]
            finally:
                con.close()
    raise ValueError(f"Unsupported file type: {filename}")


def build_database(files):
    """files is a list of (filename, bytes)."""
    con = sqlite3.connect(":memory:", check_same_thread=False)
    tables = {}
    for filename, content in files:
        for suggested, df in read_tables(filename, content):
            if len(df) > MAX_ROWS:
                raise ValueError(f"{suggested} has more than {MAX_ROWS:,} rows")
            name = table_name(suggested, tables)
            df.to_sql(name, con, index=False)
            tables[name] = df
    if not tables:
        raise ValueError("No tables found in the files")
    return con, tables
