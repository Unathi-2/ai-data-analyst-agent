"""Interactive charts for the screen."""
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
