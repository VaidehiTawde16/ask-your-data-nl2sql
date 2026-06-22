# -*- coding: utf-8 -*-
"""Streamlit UI for Ask-Your-Data. Run:  streamlit run app.py"""
import os
import streamlit as st
from engine import answer, get_connection, schema_description

st.set_page_config(page_title="Ask-Your-Data — German Used Cars", page_icon="🚗", layout="wide")
st.title("🚗 Ask-Your-Data — German Used-Car Listings")
st.caption("Ask in plain English. Claude writes the SQL; a read-only guardrail keeps it safe.")

mode = "LIVE (Claude)" if os.environ.get("ANTHROPIC_API_KEY") else "MOCK (no API key set)"
st.info(f"Mode: **{mode}**  ·  Model: `{os.environ.get('ANTHROPIC_MODEL', 'claude-sonnet-4-6')}`")

with st.expander("Dataset schema"):
    st.code(schema_description(get_connection()))

examples = [
    "What is the average price by fuel type?",
    "Show the 10 most expensive BMWs",
    "How many listings per city?",
    "Which are the cheapest electric cars?",
]
col = st.columns(len(examples))
for i, ex in enumerate(examples):
    if col[i].button(ex):
        st.session_state["q"] = ex

q = st.text_input("Your question", value=st.session_state.get("q", "What is the average price by fuel type?"))

if st.button("Ask", type="primary") or q:
    res = answer(q)
    st.subheader("Generated SQL")
    st.code(res["sql"], language="sql")
    if "error" in res:
        st.error(res["error"])
    else:
        st.subheader("Result")
        st.dataframe([dict(zip(res["columns"], row)) for row in res["rows"]], use_container_width=True)
