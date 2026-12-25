"""Free delivery vs control. Needs dashboard_data.csv.gz plus experiment_assignment.csv and customers.csv.
Run: python experiment.py"""
from math import erfc, sqrt
import pandas as pd

LAUNCH = pd.Timestamp("2026-09-28")
d = pd.read_csv("dashboard_data.csv.gz", parse_dates=["ts"])
e = pd.read_csv("experiment_assignment.csv")
e = e[e.customer_id != "C_TEST_QA"].merge(pd.read_csv("customers.csv"), on="customer_id", how="left")
e = e.set_index("customer_id")

pre = d[d.ts < LAUNCH]
night = d[(d.ts >= LAUNCH) & (d.ts.dt.hour < 4)].copy()
# margin before the fixed night store cost: add back each order's share
share = 2300 / night.groupby(["store_id", night.ts.dt.date]).order_id.transform("size")
night["cm"] = night.margin + share

e["pre_orders"] = pre.groupby("customer_id").size()
e["frequency"] = night.groupby("customer_id").size()
e["margin_per_user"] = night.groupby("customer_id").cm.sum()
e = e.fillna({"pre_orders": 0, "frequency": 0, "margin_per_user": 0})
e["conversion"] = (e.frequency > 0).astype(float)
e["aov"] = night.groupby("customer_id").gmv.mean()  # only users who ordered at night

f = e[e.experiment_group == "free_delivery"]
c = e[e.experiment_group == "control"]

def p_value(z):
    return erfc(abs(z) / sqrt(2))

print("RANDOMISATION")
n = len(e)
z = (len(f) - n / 2) / sqrt(n / 4)
print(f"users: free {len(f)}, control {len(c)}, split p = {p_value(z):.3f}")

def compare(col):
    a, b = f[col].dropna(), c[col].dropna()
    diff = a.mean() - b.mean()
    se = sqrt(a.var() / len(a) + b.var() / len(b))
    print(f"{col:16s} free {a.mean():8.3f}  control {b.mean():8.3f}  diff {diff:8.3f}"
          f"  95% CI [{diff - 1.96 * se:.3f}, {diff + 1.96 * se:.3f}]  p = {p_value(diff / se):.4f}")

compare("pre_orders")
print(pd.crosstab(e.city, e.experiment_group, normalize="columns").round(3))
print("\nRESULTS (night, since launch)")
for col in ["conversion", "frequency", "aov", "margin_per_user"]:
    compare(col)

print("\nNOVELTY: lift in night orders per user by week")
week = (night.ts.dt.normalize() - LAUNCH).dt.days // 7 + 1
t = night.assign(week=week, group=night.customer_id.map(e.experiment_group))
t = t.groupby(["week", "group"]).size().unstack()
t["lift_%"] = 100 * ((t.free_delivery / len(f)) / (t.control / len(c)) - 1)
print(t.round(1))
