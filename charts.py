"""Interactive charts and downloadable reports."""
import plotly.express as px


def make_chart(spec, data):
    kind, x, y, color = (spec.get(k) for k in ("type", "x", "y", "color"))
    if data.empty or x not in data:
        return None
    color = color if color in data else None
    if kind == "histogram":
        return px.histogram(data, x=x, color=color)
    draw = {"bar": px.bar, "line": px.line, "scatter": px.scatter}.get(kind)
    if draw is None or y not in data:
        return None
    return draw(data, x=x, y=y, color=color)


def make_report(turns):
    parts = ["# Analysis report"]
    for t in turns:
        parts += [f"## {t['question']}", t["answer"]]
        if not t["plan"]["sql"]:
            continue
        parts += [f"```sql\n{t['plan']['sql']}\n```",
                  f"Rows returned: {len(t['data'])}. First 20:", f"```\n{t['data'].head(20).to_string(index=False)}\n```"]
    return "\n\n".join(parts) + "\n"
