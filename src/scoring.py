import pandas as pd
from sqlalchemy import create_engine
import os
import matplotlib.pyplot as plt
import numpy as np

engine = create_engine(f"postgresql+psycopg2://postgres:{os.environ['PGPASSWORD']}@localhost:5432/merchant_risk")
f = pd.read_sql("SELECT * FROM merchant_risk_features", engine)
# print(f.shape)
# print(f.describe().round(2))

# 1. How are the signals spread? (most merchants should sit low, a few very high)
# f[["cb_z", "dc_z", "cb_change_pp", "dc_change_pp", "tpv_change_30_pct"]].hist(bins=40, figsize=(12, 6))
# plt.show()

# # 2. Do signals move together? (if two are almost identical, scoring both double-counts)
# print(f[["cb_z", "dc_z", "cb_change_pp", "dc_change_pp", "tpv_change_30_pct"]].corr().round(2))

# # 3. How many merchants look unusual on each signal? [expected: cb: 25 and dc: 33]
# print("cb_z >= 2:", (f.cb_z >= 2).sum(), "| dc_z >= 2:", (f.dc_z >= 2).sum())

# # 4. Which categories have the most unusual merchants?
# print(f.assign(flag=f.cb_z >= 2).groupby("category")["flag"].mean().sort_values(ascending=False).round(2))


# scoring
#scale() = how bad it looks. The multiplier = how much that clue matters. 
# cb_ok = whether we have enough evidence to believe it.
def scale(x, low, high):
    """0 at or below `low`, 1 at or above `high`, straight line between."""
    return ((x - low) / (high - low)).clip(0, 1)

# Minimum-evidence rule: a signal only counts if there are enough events behind it
cb_ok = f.cb_90 >= 5
dc_ok = f.dc_90 >= 5

pts = pd.DataFrame({"merchant_id": f.merchant_id})
pts["pts_cb_vs_peers"]  = 30 * scale(f.cb_z, 1, 4).where(cb_ok, 0)
pts["pts_cb_vs_self"]   = 25 * scale(f.cb_change_pp, 0, 2.5).where(cb_ok, 0)
pts["pts_dc_vs_peers"]  = 15 * scale(f.dc_z, 1, 4).where(dc_ok, 0)
pts["pts_dc_vs_self"]   = 20 * scale(f.dc_change_pp, 0, 4).where(dc_ok, 0)
pts["pts_volume_spike"] = 10 * scale(f.tpv_change_30_pct.abs(), 25, 100)

pts = pts.fillna(0)
point_cols = [c for c in pts.columns if c.startswith("pts_")]
pts["risk_score"] = pts[point_cols].sum(axis=1).round(1)

# now merging the calculated columns in merchant_risk_features
f2 = f.merge(pts, on="merchant_id")

# # f2["tier"] = pd.cut(f2.risk_score, [-1, 25, 50, 100], labels=["Low", "Medium", "High"])
# # f2["top_driver"] = f2[point_cols].idxmax(axis=1).str.replace("pts_", "")

high_cut = f2.risk_score.quantile(0.95)
med_cut  = f2.risk_score.quantile(0.85)
f2["tier"] = pd.cut(f2.risk_score, [-1, med_cut, high_cut, 100], labels=["Low", "Medium", "High"])
f2["top_driver"] = f2[point_cols].idxmax(axis=1).str.replace("pts_", "")
f2.loc[f2.risk_score == 0, "top_driver"] = "none" 

# print(f2.tier.value_counts())
print(f2.sort_values("risk_score", ascending=False)
        [["merchant_id", "category", "risk_score", "tier", "top_driver"]].head(15))

print(f2.risk_score.quantile([.80, .90, .95, .97, .99]).round(1))

f2.to_sql("merchant_risk_scores", engine, if_exists="replace", index=False)

# checking how many 
labels = pd.read_sql("SELECT merchant_id, planted_risk_type, onset_date FROM merchant_labels", engine)
e = f2.merge(labels, on="merchant_id")
e["planted"] = e.planted_risk_type != "normal"
e = e.sort_values("risk_score", ascending=False).reset_index(drop=True)

for n in (25, 35, 50):
    caught = e.head(n).planted.sum()
    print(f"Top {n}: caught {caught} of 25 | precision {caught/n:.0%} | recall {caught/25:.0%}")

print(e.groupby("planted_risk_type").risk_score.describe().round(1))
print(e.groupby("planted_risk_type").tier.value_counts().unstack(fill_value=0))

# The planted merchants that fell outside the top 35, with their onset dates
print(e[e.planted & (e.index >= 35)]
      [["merchant_id", "planted_risk_type", "onset_date", "risk_score", "txn_90", "cb_90", "dc_90"]])