-- 1. Daily totals must equal the raw tables
SELECT SUM(txn_count) AS tx,           -- expect 1,852,394
       SUM(chargebacks) AS cb,         -- expect 11,128
       SUM(refunds) AS rf,             -- expect 65,596
       SUM(declines) AS dc             -- expect 87,100
FROM merchant_daily_metrics;

-- 2. Monthly TPV must equal raw TPV (difference expected: 0)
SELECT (SELECT SUM(tpv) FROM merchant_monthly_kpi) - (SELECT SUM(amt) FROM transactions) AS tpv_diff;

-- 3. Only the last two months should be immature (expect Nov and Dec 2020 only)
SELECT month_start, is_mature FROM merchant_monthly_kpi
WHERE NOT is_mature GROUP BY 1, 2 ORDER BY 1;

-- 4. Rows in the daily table (about 500K)
SELECT COUNT(*) FROM merchant_daily_metrics;