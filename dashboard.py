"""Key figures and a quick chart for a table."""
import plotly.express as px
import streamlit as st


def show_dashboard(df):
    a, b, c, d = st.columns(4)
    a.metric("Rows", f"{len(df):,}")
    b.metric("Columns", len(df.columns))
    c.metric("Missing values", f"{int(df.isna().sum().sum()):,}")
    d.metric("Duplicate rows", f"{int(df.astype(str).duplicated().sum()):,}")
    numbers = list(df.select_dtypes("number").columns)
    if numbers:
        column = st.selectbox("Number to explore", numbers)
        values = df[column].dropna()
        if len(values):
            for box, (label, value) in zip(st.columns(4), [("Average", values.mean()), ("Median", values.median()),
                                                           ("Minimum", values.min()), ("Maximum", values.max())]):
                box.metric(label, f"{value:,.2f}")
            st.plotly_chart(px.histogram(df, x=column), key="distribution")
    st.subheader("Preview")
    st.dataframe(df.head(100))
