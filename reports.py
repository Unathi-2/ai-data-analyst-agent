"""Word and PDF reports with charts."""
import io
from xml.sax.saxutils import escape
import pandas as pd
from matplotlib.figure import Figure


def chart_png(spec, data):
    kind, x, y, color = (spec.get(k) for k in ("type", "x", "y", "color"))
    if data.empty or x not in data or kind not in ("bar", "line", "scatter", "histogram"):
        return None
    if kind != "histogram" and (y not in data or not pd.api.types.is_numeric_dtype(data[y])):
        return None
    fig = Figure(figsize=(7, 3.8))
    ax = fig.subplots()
    groups = list(data.groupby(color))[:10] if color in data and color != x else [(None, data)]
    for label, g in groups:
        if kind == "histogram":
            ax.hist(g[x].dropna(), label=label, alpha=0.7)
            continue
        xs = g[x]
        if kind == "line" and not pd.api.types.is_numeric_dtype(xs):
            parsed = pd.to_datetime(xs, errors="coerce", format="ISO8601")
            xs = parsed if parsed.notna().all() else xs
        if kind == "bar":
            ax.bar(xs.astype(str), g[y], label=label)
        elif kind == "line":
            ax.plot(xs, g[y], label=label)
        else:
            ax.scatter(xs, g[y], label=label, s=12)
    ax.set_xlabel(x)
    ax.set_ylabel("count" if kind == "histogram" else y)
    if len(groups) > 1:
        ax.legend()
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    out = io.BytesIO()
    fig.savefig(out, format="png", dpi=150)
    out.seek(0)
    return out


def clean(text):
    return "".join(c for c in str(text) if c in "\n\t" or ord(c) >= 32)


def preview(data):
    return data.iloc[:15, :6].astype(str).apply(lambda s: s.str.slice(0, 30))


def word_report(turns):
    from docx import Document
    from docx.shared import Inches
    doc = Document()
    doc.add_heading("Analysis report", 0)
    for t in turns:
        doc.add_heading(clean(t["question"]), 1)
        doc.add_paragraph(clean(t["answer"]))
        if not t["plan"]["sql"]:
            continue
        image = chart_png(t["plan"].get("chart") or {}, t["data"])
        if image:
            doc.add_picture(image, width=Inches(6))
        small = preview(t["data"])
        if len(small.columns):
            table = doc.add_table(rows=1, cols=len(small.columns), style="Light List Accent 1")
            for i, name in enumerate(small.columns):
                table.rows[0].cells[i].text = clean(name)
            for row in small.itertuples(index=False):
                for cell, value in zip(table.add_row().cells, row):
                    cell.text = clean(value)
        doc.add_paragraph(f"Rows returned: {len(t['data'])}. SQL used:")
        doc.add_paragraph(clean(t["plan"]["sql"]))
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def pdf_report(turns):
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table
    style = getSampleStyleSheet()
    text = lambda s, name="BodyText": Paragraph(escape(clean(s)).replace("\n", "<br/>"), style[name])
    story = [text("Analysis report", "Title")]
    for t in turns:
        story += [text(t["question"], "Heading2"), text(t["answer"]), Spacer(1, 8)]
        if not t["plan"]["sql"]:
            continue
        image = chart_png(t["plan"].get("chart") or {}, t["data"])
        if image:
            story.append(Image(image, width=450, height=244))
        small = preview(t["data"])
        if len(small.columns):
            rows = [[text(v) for v in small.columns]] + [[text(v) for v in r] for r in small.values.tolist()]
            story.append(Table(rows, style=[("GRID", (0, 0), (-1, -1), 0.5, colors.grey)]))
        story += [Spacer(1, 6), text(f"Rows returned: {len(t['data'])}. SQL used:"), text(t["plan"]["sql"])]
    out = io.BytesIO()
    SimpleDocTemplate(out).build(story)
    return out.getvalue()
