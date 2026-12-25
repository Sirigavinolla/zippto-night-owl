"""Zippto Night Owl: cleaning + the 12 questions.
Run: python zippto_analysis.py  (keep the unzipped dataset files in the same folder)"""
import numpy as np
import pandas as pd

LAUNCH = pd.Timestamp("2026-09-28")
orders = pd.read_csv("orders.csv")
rows_raw = len(orders)

# 1. Time: rows ending in Z are UTC (legacy_pos). Convert to IST (+5h30m).
utc = orders.created_at.str.endswith("Z")
t = pd.to_datetime(orders.created_at.str.replace("T", " ").str.rstrip("Z"))
orders["ts"] = t + pd.to_timedelta(np.where(utc, 330, 0), unit="m")

# 2. City spellings
cities = {"bombay": "Mumbai", "mumbai": "Mumbai", "bengaluru": "Bengaluru",
          "bangalore": "Bengaluru", "blr": "Bengaluru", "gurgaon": "Gurugram",
          "gurugram": "Gurugram", "hyderabad": "Hyderabad", "hyd": "Hyderabad"}
orders["city"] = orders.city.str.strip().str.lower().map(cities)

# 3. Duplicates (same order_id and status), then test orders
dups = orders.duplicated(["order_id", "status"]).sum()
clean = orders.drop_duplicates(["order_id", "status"])
tests = clean.is_test.sum()
clean = clean[~clean.is_test]

# 4. Refunds are negative rows with ids like O0306630-R
ref = clean[clean.status == "REFUNDED"]
ref_amt = (-ref.gmv).groupby(ref.order_id.str.replace("-R", "", regex=False)).sum()
d = clean[clean.status == "DELIVERED"].copy()
d["refund"] = d.order_id.map(ref_amt).fillna(0)
d["night"] = d.ts.dt.hour < 4
s = d[d.ts >= LAUNCH].copy()

print(f"raw rows {rows_raw}, duplicates removed {dups}, test rows removed {tests}")
print("Q1 delivered orders:", len(d))
g = s.groupby("city")[["gmv", "refund"]].sum()
print("Q2 net GMV by city:\n", (g.gmv - g.refund).sort_values(ascending=False).round(0))
print("Q3 night share %:", round(100 * s.night.mean(), 2))
print("Q4 AOV (False=day, True=night):\n", s.groupby("night").gmv.mean().round(2))
s["ontime"] = s.delivered_minutes <= s.promised_minutes
print("Q5 on-time %:\n", (100 * s.groupby("night").ontime.mean()).round(2))

# 5. Contribution margin (formula from cost_sheet.json)
rider = pd.read_csv("cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
s["cm"] = 0.22 * (s.gmv - s.discount) + s.delivery_fee - s.ts.dt.hour.map(rider) - 7
stores = pd.read_csv("stores.csv")
night_stores = stores[stores.night_enabled]
nights = 56  # 28 Sep to 22 Nov
night = s[s.night]
store_cost = 2300 * nights * len(night_stores)
print("Q6 margin/order night:", round((night.cm.sum() - store_cost) / len(night), 2),
      "day:", round(s[~s.night].cm.mean(), 2))
city = night.groupby("city").cm.sum() - night_stores.groupby("city").size() * 2300 * nights
print("Q7 night margin/order by city:\n", (city / night.groupby("city").size()).sort_values().round(2))

per_cust = night.groupby("customer_id").size()
print("Q8 night repeat %:", round(100 * (per_cust >= 2).mean(), 2))
r = s.groupby("night")[["refund", "gmv"]].sum()
print("Q9 refund rate %:\n", (100 * r.refund / r.gmv).round(2))
print("Q10 duplicate rows removed:", dups)
print("Q11 raw UTC rows:", utc.sum())

exp = pd.read_csv("experiment_assignment.csv")
exp = exp[exp.customer_id != "C_TEST_QA"]
exp["n"] = exp.customer_id.map(per_cust).fillna(0)
x = exp.groupby("experiment_group").n.agg(["size", "mean", "std"])
lift = 100 * (x["mean"]["free_delivery"] / x["mean"]["control"] - 1)
diff = x["mean"]["free_delivery"] - x["mean"]["control"]
se = np.sqrt((x["std"] ** 2 / x["size"]).sum())
print("Q12:\n", x.round(4), "\nlift %:", round(lift, 2),
      "| difference 95% CI:", round(diff - 1.96 * se, 3), round(diff + 1.96 * se, 3))

# Randomisation check: pre-launch orders per user should be similar
exp["pre"] = exp.customer_id.map(d[d.ts < LAUNCH].groupby("customer_id").size()).fillna(0)
print("Pre-launch orders per user:\n", exp.groupby("experiment_group").pre.mean().round(3))
