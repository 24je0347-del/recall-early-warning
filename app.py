"""Dashboard:  streamlit run app.py"""
import json

import pandas as pd
import streamlit as st

from src import config as C

KEY = ["make", "model", "model_year", "system"]

st.set_page_config(page_title="Recall early warning", layout="wide")
st.title("Could this car recall have been spotted earlier?")

sample = st.sidebar.toggle("Show fake test data",
                           value=not (C.ROOT / "outputs" / "summary.json").exists())
out = C.paths(sample)[1]
if not (out / "summary.json").exists():
    st.info("No results yet. Run `python run.py` first.")
    st.stop()
if sample:
    st.warning("SYNTHETIC DATA: invented vehicles, for testing only.")

s = json.loads((out / "summary.json").read_text())
a, b, c, d = st.columns(4)
a.metric("Alerts followed by a recall", f"{s['precision']:.0%}")
b.metric("Same for a random busy month", f"{s['random_busy_month']:.0%}")
c.metric("Recalls warned in advance", f"{s['recall_coverage']:.0%}")
lead = s["median_lead_months"]
d.metric("Median warning", "n/a" if lead is None else f"{lead:.0f} months")

alerts = pd.read_csv(out / "alerts.csv", parse_dates=["month"])
monthly = pd.read_csv(out / "monthly_alerted.csv", parse_dates=["month"])
recalls = pd.read_csv(out / "recalls_alerted.csv", parse_dates=["month"])
if alerts.empty:
    st.info("No alerts in the test period.")
    st.stop()

st.subheader("Explore one vehicle")
pick = alerts
for col, label, box in zip(KEY, ["Make", "Model", "Model year", "System"],
                           st.columns(4)):
    value = box.selectbox(label, sorted(pick[col].unique()))
    pick = pick[pick[col] == value]

first = pick.iloc[0]


def same(df):
    for col in KEY:
        df = df[df[col] == first[col]]
    return df


st.line_chart(same(monthly).set_index("month")["n"], y_label="Complaints per month")
left, right = st.columns(2)
left.write("**Alerts**")
left.dataframe(pick[["month", "n", "base_mean", "hit", "lead_months"]], hide_index=True)
right.write("**Recalls (month reported)**")
right.dataframe(same(recalls)[["month", "campaigns"]], hide_index=True)

st.subheader("True alerts vs false alarms")
st.dataframe(pd.read_csv(out / "keywords.csv"), hide_index=True)
