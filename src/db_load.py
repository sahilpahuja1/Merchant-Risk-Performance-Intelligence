import io, os
import pandas as pd
import psycopg2

conn = psycopg2.connect(
    host="localhost", port=5432, dbname="merchant_risk",
    user="postgres", password={os.environ['PGPASSWORD']},   # set this in your terminal first
)
cur = conn.cursor()

def copy_df(df, table, columns):
    """Stream a DataFrame into a table using COPY."""
    buf = io.StringIO()
    df[columns].to_csv(buf, index=False, header=False)
    buf.seek(0)
    cur.copy_expert(f"COPY {table} ({', '.join(columns)}) FROM STDIN WITH (FORMAT csv)", buf)
    print(f"loaded {table}: {len(df):,} rows")

# Order matters: parent tables first, because of the foreign keys
m = pd.read_csv("synthetic/merchants.csv")
copy_df(m, "merchants", ["merchant_id", "merchant", "category", "region", "onboarding_date", "mdr_pct"])

for chunk in pd.read_csv("clean/transactions_clean.csv", chunksize=500_000):
    copy_df(chunk, "transactions",
            ["trans_num", "trans_ts", "card_id", "merchant_id", "amt",
             "state", "city_pop", "merch_lat", "merch_long", "is_fraud"])

copy_df(pd.read_csv("synthetic/chargebacks.csv"), "chargebacks",
        ["trans_num", "merchant_id", "chargeback_ts", "chargeback_amt", "reason"])
copy_df(pd.read_csv("synthetic/refunds.csv"), "refunds",
        ["trans_num", "merchant_id", "refund_ts", "refund_amt"])
copy_df(pd.read_csv("synthetic/declines.csv"), "declines",
        ["merchant_id", "attempt_ts", "attempt_amt", "decline_reason"])
copy_df(pd.read_csv("synthetic/merchant_labels.csv"), "merchant_labels",
        ["merchant_id", "planted_risk_type", "onset_date"])

conn.commit()
cur.close(); conn.close()