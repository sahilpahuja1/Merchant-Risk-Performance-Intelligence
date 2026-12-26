import os, json, csv, datetime
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text

st.set_page_config(page_title="Merchant Risk Review", layout="wide")

@st.cache_resource
def engine():
    return create_engine(f"postgresql+psycopg2://postgres:{os.environ['PGPASSWORD']}@localhost:5432/merchant_risk")

@st.cache_data
def load_scores():
    df = pd.read_sql("SELECT * FROM merchant_risk_scores", engine())
    df["tier"] = pd.Categorical(df.tier.astype(str), ["High", "Medium", "Low"], ordered=True)
    return df.sort_values("risk_score", ascending=False)

def load_briefs():
    return json.load(open("brief_cache.json")) if os.path.exists("brief_cache.json") else {}

scores = load_scores()

st.title("Merchant Risk Review")
st.caption("Scores come from SQL and Python. The AI only explains them, and every number in a brief is checked against the data.")

# ---- Filters ----
c1, c2 = st.columns(2)
tiers = c1.multiselect("Tier", ["High", "Medium", "Low"], default=["High"])
cats = c2.multiselect("Category", sorted(scores.category.unique()))
view = scores[scores.tier.isin(tiers)]
if cats:
    view = view[view.category.isin(cats)]

cols = ["merchant_id", "category", "risk_score", "tier", "top_driver",
        "cb_rate_90", "cb_peer_avg", "cb_change_pp", "dc_rate_90", "dc_change_pp"]
st.dataframe(view[cols].round(2), hide_index=True, use_container_width=True)

if view.empty:
    st.stop()

# ---- Merchant detail ----
mid = int(st.selectbox("Select a merchant", view.merchant_id.tolist()))
m = scores[scores.merchant_id == mid].iloc[0]

st.subheader(f"Merchant {mid} ({m.category})")
k = st.columns(5)
k[0].metric("Risk score", f"{m.risk_score:.1f}")
k[1].metric("Tier", str(m.tier))
k[2].metric("Top driver", m.top_driver)
k[3].metric("Chargeback rate 90d", f"{m.cb_rate_90:.2f}%", f"peers {m.cb_peer_avg:.2f}%", delta_color="off")
k[4].metric("Change vs own past", f"{m.cb_change_pp:+.2f} pp")

left, right = st.columns(2)

with left:
    st.markdown("#### AI brief")
    briefs = load_briefs()
    r = briefs.get(str(mid))
    if r is None:
        st.info("No brief generated yet for this merchant.")
        if st.button("Generate brief (uses API quota)"):
            from AI import make_brief_cached
            make_brief_cached(mid)
            st.rerun()
    elif r["brief"] is None:
        st.warning("The brief failed validation, so it is not shown.")
    else:
        b = r["brief"]
        st.write(b["summary"])
        st.markdown("**Top reasons**")
        for x in b["top_reasons"]:
            st.markdown(f"- {x}")
        st.markdown("**Suggested checks**")
        for x in b["suggested_checks"]:
            st.markdown(f"- {x}")
        st.caption(f"Confidence: {b['confidence']} | Numbers validated against the data")
        with st.expander("Facts given to the AI"):
            st.json(r["facts"])

with right:
    st.markdown("#### Monthly chargebacks (mature months)")
    kpi = pd.read_sql(
        text("SELECT month_start, chargebacks FROM merchant_monthly_kpi "
             "WHERE merchant_id = :m AND is_mature ORDER BY month_start"),
        engine(), params={"m": mid})
    st.bar_chart(kpi.set_index("month_start"))
    st.caption("Small counts: one or two chargebacks can swing a monthly rate.")

# ---- Analyst decision ----
st.markdown("#### Analyst decision")
note = st.text_input("Note (optional)", key=f"note{mid}")
d1, d2, _ = st.columns([1, 1, 4])
for label, col in (("Escalate", d1), ("Dismiss", d2)):
    if col.button(label, key=f"{label}{mid}"):
        with open("analyst_decisions.csv", "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([datetime.datetime.now().isoformat(), mid, label, note])
        st.success(f"Recorded: {label} for merchant {mid}")

st.caption("Synthetic chargebacks, refunds and declines on real transactions (Sparkov). "
           "The model recommends; the analyst decides.")