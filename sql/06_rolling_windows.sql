DROP TABLE IF EXISTS merchant_rolling;

CREATE TABLE merchant_rolling AS
WITH w AS (
    SELECT merchant_id, day,
           ROW_NUMBER() OVER (PARTITION BY merchant_id ORDER BY day) AS days_history,
           -- recent windows
           SUM(txn_count)  OVER w30  AS txn_30,
           SUM(tpv)        OVER w30  AS tpv_30,
           SUM(txn_count)  OVER w90  AS txn_90,
           SUM(chargebacks) OVER w90 AS cb_90,
           SUM(refunds)    OVER w90  AS rf_90,
           SUM(declines)   OVER w90  AS dc_90,
           -- long window, used later as the baseline
           SUM(txn_count)  OVER w180 AS txn_180,
           SUM(chargebacks) OVER w180 AS cb_180,
           SUM(refunds)    OVER w180 AS rf_180,
           SUM(declines)   OVER w180 AS dc_180
    FROM merchant_daily_metrics
    WINDOW w30  AS (PARTITION BY merchant_id ORDER BY day ROWS BETWEEN 29  PRECEDING AND CURRENT ROW),
           w90  AS (PARTITION BY merchant_id ORDER BY day ROWS BETWEEN 89  PRECEDING AND CURRENT ROW),
           w180 AS (PARTITION BY merchant_id ORDER BY day ROWS BETWEEN 179 PRECEDING AND CURRENT ROW)
),
b AS (
    SELECT w.*,
           -- baseline = the 180 days that ended 90 days ago
           LAG(txn_180, 90) OVER p AS base_txn,
           LAG(cb_180, 90)  OVER p AS base_cb,
           LAG(rf_180, 90)  OVER p AS base_rf,
           LAG(dc_180, 90)  OVER p AS base_dc,
           LAG(tpv_30, 30)  OVER p AS tpv_prev_30
    FROM w
    WINDOW p AS (PARTITION BY merchant_id ORDER BY day)
)
SELECT merchant_id, day, days_history,
       txn_30, tpv_30, tpv_prev_30,
       txn_90, cb_90, rf_90, dc_90,
       base_txn, base_cb, base_rf, base_dc,
       100.0 * cb_90 / NULLIF(txn_90, 0)            AS cb_rate_90,
       100.0 * base_cb / NULLIF(base_txn, 0)        AS cb_rate_base,
       100.0 * rf_90 / NULLIF(txn_90, 0)            AS rf_rate_90,
       100.0 * base_rf / NULLIF(base_txn, 0)        AS rf_rate_base,
       100.0 * dc_90 / NULLIF(txn_90 + dc_90, 0)    AS dc_rate_90,
       100.0 * base_dc / NULLIF(base_txn + base_dc, 0) AS dc_rate_base,
       100.0 * (tpv_30 - tpv_prev_30) / NULLIF(tpv_prev_30, 0) AS tpv_change_30_pct
FROM b;

ALTER TABLE merchant_rolling ADD PRIMARY KEY (merchant_id, day);
ANALYZE merchant_rolling;