import pandas as pd 
import hashlib
import os

train = pd.read_csv("raw_data/fraudTrain.csv", index_col=0)
test = pd.read_csv("raw_data/fraudTest.csv", index_col=0)

train["trans_ts"] = pd.to_datetime(train["trans_date_trans_time"], format="%Y-%m-%d %H:%M:%S")
test["trans_ts"] = pd.to_datetime(test["trans_date_trans_time"], format="%d-%m-%Y %H:%M")

df = pd.concat([train, test], ignore_index=True)

# print(df.shape)
# print(df.dtypes)

# # identifying duplicates and nulls
# print(df["trans_num"].duplicated().sum())
# print(df.isna().sum())

# how many merchants and categories
# print(df["merchant"].nunique())
# print(df["category"].nunique())

# fraud rate overall and by category 
# print(df["is_fraud"].mean())
# print(df.groupby("merchant")["is_fraud"].agg(["count", "mean"]).sort_values("mean", ascending=False))

# transaction per merchant
print(df.groupby("merchant")["trans_num"].count())

# fraud by month
# print(df.groupby(df["trans_ts"].dt.to_period("M"))["is_fraud"].agg(["count", "sum", "mean"]))

# fraud per merchant
# print(df.groupby("merchant")["is_fraud"].agg(["count", "sum"]))


# df["merchant"] = df["merchant"].str.replace("fraud_", "", regex=False)
# df["merchant_id"] = df["merchant"].astype("category").cat.codes+1
# df["card_id"] = df["cc_num"].astype(str).apply(lambda x: hashlib.sha256(x.encode()).hexdigest()[:12])

# keep = ["trans_num", "trans_ts", "card_id", "merchant_id", "merchant", "category", "amt", "state", "city_pop", "merch_lat", "merch_long", "is_fraud"]
# os.makedirs("clean", exist_ok=True)
# df[keep].to_csv("clean/transactions_clean.csv", index=False)

# print(df.groupby("category")["is_fraud"].agg(["count", "sum", "mean"]).sort_values("mean", ascending=False))

# m = df.groupby("merchant")["is_fraud"].agg(["count", "sum"])
# # print(m["sum"].describe())

# print(f"merchants with zero frauds:", (m["sum"] == 0).sum())


# transactions per merchant
# print(m["count"].describe())
# print(f"merchants under 500 transactions:", (m["count"]<100).sum())
# print(df["category"])