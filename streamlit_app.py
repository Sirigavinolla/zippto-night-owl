import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
BANDS = ["Night (00-04)", "Morning (04-12)", "Afternoon (12-18)", "Evening (18-24)"]


@st.cache_data
def load():
    d = pd.read_csv("dashboard_data.csv.gz", parse_dates=["ts"])
    d["week"] = (((d.ts.dt.normalize() - pd.Timestamp("2026-08-03")).dt.days // 7) + 1).clip(upper=16)
    d["band"] = pd.cut(d.ts.dt.hour, [-1, 3, 11, 17, 23], labels=BANDS).astype(str)
    return d


def kpis(x):
    repeat = x.groupby("customer_id").size()
    return {
        "Orders": len(x),
        "GMV (Rs)": x.gmv.sum(),
        "AOV (Rs)": x.gmv.mean(),
        "Margin/order (Rs)": x.margin.mean(),
        "Repeat rate %": 100 * (repeat >= 2).mean(),
        "On-time %": 100 * x.on_time.mean(),
    }


data = load()
st.title("Zippto Night Owl")
st.caption("Cleaned, delivered orders. Night = 00:00-04:00 IST. Launch = week 9 (28 Sep 2026).")

city = st.sidebar.multiselect("City", sorted(data.city.unique()), help="Empty = all")
band = st.sidebar.multiselect("Hour band", BANDS, help="Empty = all")
group = st.sidebar.multiselect("Experiment group", sorted(data.group.unique()), help="Empty = all")
weeks = st.sidebar.slider("Week", 1, 16, (9, 16))

x = data[data.week.between(*weeks)]
for column, chosen in [("city", city), ("band", band), ("group", group)]:
    if chosen:
        x = x[x[column].isin(chosen)]
if x.empty:
    st.warning("No orders match these filters.")
    st.stop()

k = kpis(x)
for col, (name, value) in zip(st.columns(6), k.items()):
    if name == "GMV (Rs)":
        col.metric("GMV (Rs crore)", f"{value / 1e7:,.2f}")
    else:
        col.metric(name, f"{value:,.0f}" if name == "Orders" else f"{value:,.2f}")
st.caption("Margin includes night store cost, shared across that store-night's orders. "
           "Repeat rate = customers with 2+ orders within the current filters.")

st.subheader("Weekly trend")
metric = st.selectbox("Metric", list(k))
trend = pd.DataFrame({w: kpis(g) for w, g in x.groupby("week")}).T
trend.index = [f"W{w:02d}" for w in trend.index]
points = trend[metric].rename("value").rename_axis("week").reset_index()
# Not interactive, so scrolling cannot zoom the chart; bars always start at zero.
bars = alt.Chart(points).mark_bar().encode(
    x=alt.X("week:N", title="Week", axis=alt.Axis(labelAngle=0)),
    y=alt.Y("value:Q", title=metric),
    tooltip=["week", alt.Tooltip("value:Q", format=",.2f")],
)
st.altair_chart(bars, width="stretch")

st.subheader("Drill down")
level = st.radio("Break down by", ["city", "band", "store_id", "group"], horizontal=True)
table = pd.DataFrame({key: kpis(g) for key, g in x.groupby(level)}).T
st.dataframe(table.round(2), width="stretch")
st.bar_chart(table["Margin/order (Rs)"])

pick = st.selectbox("See orders for", list(table.index))
st.dataframe(x[x[level] == pick].head(500)[
    ["order_id", "ts", "city", "store_id", "group", "gmv", "refund", "margin", "on_time"]],
    hide_index=True)
