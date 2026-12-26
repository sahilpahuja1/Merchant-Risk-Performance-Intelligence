import numpy as np, pandas as pd
from pathlib import Path

rng = np.random.default_rng(42)
Path("synthetic").mkdir(parents=True, exist_ok=True)
END = pd.Timestamp("2020-12-31 23:59:59")

tx = pd.read_csv("clean/transactions_clean.csv", parse_dates=["trans_ts"])

# ---------- 1. Merchant master ----------
g = tx.groupby("merchant_id")
m = g.agg(merchant=("merchant", "first"),
          category=("category", lambda s: s.mode()[0]),
          lat=("merch_lat", "mean"), lon=("merch_long", "mean"),
          first_txn=("trans_ts", "min"), n_txn=("trans_num", "count")).reset_index()

# Approximate region from merchant coordinates (a proxy, not real address data)
m["region"] = np.select(
    [m.lon < -104, (m.lat < 37) & (m.lon >= -104), (m.lat >= 37) & (m.lon < -85)],
    ["West", "South", "Midwest"], default="Northeast")
m["onboarding_date"] = m.first_txn - pd.to_timedelta(rng.integers(30, 400, len(m)), unit="D")
m["mdr_pct"] = rng.uniform(1.4, 3.2, len(m)).round(2)
# print(m)

# # Hidden per-merchant behaviour
m["ff_rate"] = rng.gamma(2, 0.001, len(m))                       # friendly-fraud baseline ~0.2%
m["decline_rate"] = np.clip(rng.lognormal(np.log(0.04), 0.4, len(m)), 0.01, 0.15)
online = m.category.str.endswith("_net")
m["refund_rate"] = np.clip(np.where(online, 0.06, 0.03) * rng.lognormal(0, 0.3, len(m)), 0.005, 0.15)

# ---------- 2. Planted deterioration ----------
eligible = m.loc[m.n_txn >= 2000, "merchant_id"].values
planted = rng.choice(eligible, 25, replace=False)
print(planted)
ptype = {mid: "chargeback_surge" for mid in planted[:15]}
ptype.update({mid: "decline_surge" for mid in planted[15:]})
onset = {mid: pd.Timestamp("2020-06-01") + pd.Timedelta(days=int(rng.integers(0, 120)))
         for mid in planted}

tx["ptype"] = tx.merchant_id.map(ptype)
tx["onset"] = tx.merchant_id.map(onset)
tx = tx.merge(m[["merchant_id", "ff_rate", "refund_rate"]], on="merchant_id")

# ---------- 3. Chargebacks ----------
days = (tx.trans_ts - tx.onset).dt.days.clip(lower=0).fillna(0)
ramp = np.minimum(days / 60, 1)                                  # builds up over 60 days
p_cb = np.where(tx.is_fraud == 1, 0.8, tx.ff_rate)
p_cb = np.clip(p_cb + np.where(tx.ptype == "chargeback_surge", 0.03 * ramp, 0), 0, 1)

cb = tx[rng.random(len(tx)) < p_cb].copy()
cb["chargeback_ts"] = cb.trans_ts + pd.to_timedelta(rng.integers(7, 46, len(cb)), unit="D")
cb["reason"] = np.where(cb.is_fraud == 1, "fraud",
                        rng.choice(["not_received", "not_as_described", "unrecognized"], len(cb)))
cb = cb[cb.chargeback_ts <= END]                                 # chargebacks after data end are not yet known
cb[["trans_num", "merchant_id", "chargeback_ts", "amt", "reason"]].rename(
    columns={"amt": "chargeback_amt"}).to_csv("synthetic/chargebacks.csv", index=False)

# # ---------- 4. Refunds ----------
rf = tx[(tx.is_fraud == 0) & (rng.random(len(tx)) < tx.refund_rate)].copy()
rf["refund_ts"] = rf.trans_ts + pd.to_timedelta(rng.integers(1, 31, len(rf)), unit="D")
rf["refund_amt"] = np.where(rng.random(len(rf)) < 0.85, rf.amt, rf.amt * rng.uniform(0.2, 0.9, len(rf)))
rf = rf[rf.refund_ts <= END]
rf[["trans_num", "merchant_id", "refund_ts", "refund_amt"]].to_csv("synthetic/refunds.csv", index=False)

# ---------- 5. Declines ----------
reasons = ["insufficient_funds", "do_not_honor", "suspected_fraud", "expired_card", "invalid_cvv"]
probs = [0.45, 0.25, 0.15, 0.08, 0.07]
groups = dict(tuple(tx.groupby("merchant_id")[["trans_ts", "amt"]]))
parts = []
for r in m.itertuples():
    t = groups[r.merchant_id]
    n = int(round(len(t) * r.decline_rate / (1 - r.decline_rate)))
    d = t.sample(n, replace=True, random_state=int(r.merchant_id))
    if ptype.get(r.merchant_id) == "decline_surge":
        after = t[t.trans_ts >= onset[r.merchant_id]]
        extra = after.sample(int(len(after) * 0.08), replace=True, random_state=int(r.merchant_id)) # after sep 2020 chosen sample values 8% more decline rates were added
        d = pd.concat([d, extra])
    d = d.assign(merchant_id=r.merchant_id)
    parts.append(d)
dc = pd.concat(parts, ignore_index=True)
dc["attempt_ts"] = dc.trans_ts + pd.to_timedelta(rng.integers(-3600, 3600, len(dc)), unit="s")
dc["decline_reason"] = rng.choice(reasons, len(dc), p=probs)
dc[["merchant_id", "attempt_ts", "amt", "decline_reason"]].rename(
    columns={"amt": "attempt_amt"}).to_csv("synthetic/declines.csv", index=False)

# ---------- 6. Save merchants and hidden labels ----------
m[["merchant_id", "merchant", "category", "region", "onboarding_date", "mdr_pct"]] \
    .to_csv("synthetic/merchants.csv", index=False)
labels = m[["merchant_id"]].copy()
labels["planted_risk_type"] = labels.merchant_id.map(ptype).fillna("normal")
labels["onset_date"] = labels.merchant_id.map(onset)
labels.to_csv("synthetic/merchant_labels.csv", index=False)

print("chargebacks:", len(cb), "| refunds:", len(rf), "| declines:", len(dc))
print("overall chargeback rate:", len(cb) / len(tx))

import pandas as pd
import matplotlib.pyplot as plt

tx = pd.read_csv("clean/transactions_clean.csv", parse_dates=["trans_ts"])
cb = pd.read_csv("synthetic/chargebacks.csv", parse_dates=["chargeback_ts"])
labels = pd.read_csv("synthetic/merchant_labels.csv", parse_dates=["onset_date"])

# Attach the SALE date to each chargeback, so rates are measured by when the sale happened
cb = cb.merge(tx[["trans_num", "trans_ts"]], on="trans_num")
tx["sale_month"] = tx.trans_ts.dt.to_period("M")
cb["sale_month"] = cb.trans_ts.dt.to_period("M")

def monthly_cb_rate(mid):
    t = tx[tx.merchant_id == mid].groupby("sale_month").size()
    c = cb[cb.merchant_id == mid].groupby("sale_month").size()
    return c.reindex(t.index, fill_value=0) / t * 100

surge = labels[labels.planted_risk_type == "chargeback_surge"].iloc[0]
normal_id = labels[labels.planted_risk_type == "normal"].merchant_id.iloc[0]

fig, ax = plt.subplots(figsize=(10, 4))
monthly_cb_rate(surge.merchant_id).plot(ax=ax, label=f"surge merchant {surge.merchant_id}")
monthly_cb_rate(normal_id).plot(ax=ax, label=f"normal merchant {normal_id}")
ax.axvline(surge.onset_date.to_period("M"), color="red", linestyle="--", label="onset")
ax.set_ylabel("chargeback rate (%)"); ax.legend(); plt.show()

# Check 3: average chargeback rate by group, using only "mature" sales (Jun 1 to Nov 15, 2020)
w = (tx.trans_ts >= "2020-06-01") & (tx.trans_ts <= "2020-11-15")
cbw = cb[(cb.trans_ts >= "2020-06-01") & (cb.trans_ts <= "2020-11-15")]
rate = (cbw.groupby("merchant_id").size()
        .reindex(labels.merchant_id, fill_value=0) / tx[w].groupby("merchant_id").size()) * 100
print(rate.groupby(labels.set_index("merchant_id").planted_risk_type).describe().round(2))