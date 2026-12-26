DROP TABLE IF EXISTS merchant_monthly_kpi;
DROP TABLE IF EXISTS merchant_daily_metrics;

CREATE TABLE merchant_daily_metrics AS
WITH last_day AS (
    SELECT MAX(trans_ts)::date AS d FROM transactions
),
first_day AS (                       -- each merchant's first sale date
    SELECT merchant_id, MIN(trans_ts)::date AS d
    FROM transactions GROUP BY merchant_id
),
spine AS (                           -- one row per merchant per calendar day, so quiet days show as 0
    SELECT f.merchant_id, g::date AS day
    FROM first_day f
    CROSS JOIN last_day l
    CROSS JOIN LATERAL generate_series(f.d, l.d, interval '1 day') AS g
),
tx_d AS (
    SELECT merchant_id, trans_ts::date AS day,
           COUNT(*) AS txn_count, SUM(amt) AS tpv
    FROM transactions GROUP BY 1, 2
),
cb_d AS (                            -- chargebacks credited to the SALE date
    SELECT t.merchant_id, t.trans_ts::date AS day,
           COUNT(*) AS chargebacks, SUM(c.chargeback_amt) AS chargeback_amt
    FROM chargebacks c JOIN transactions t USING (trans_num)
    GROUP BY 1, 2
),
rf_d AS (                            -- refunds credited to the SALE date
    SELECT t.merchant_id, t.trans_ts::date AS day,
           COUNT(*) AS refunds, SUM(r.refund_amt) AS refund_amt
    FROM refunds r JOIN transactions t USING (trans_num)
    GROUP BY 1, 2
),
dc_d AS (                            -- declines have no sale, so they use the attempt date
    SELECT merchant_id, attempt_ts::date AS day, COUNT(*) AS declines
    FROM declines GROUP BY 1, 2
)
SELECT s.merchant_id, s.day,
       COALESCE(t.txn_count, 0)        AS txn_count,
       COALESCE(t.tpv, 0)              AS tpv,
       COALESCE(c.chargebacks, 0)      AS chargebacks,
       COALESCE(c.chargeback_amt, 0)   AS chargeback_amt,
       COALESCE(r.refunds, 0)          AS refunds,
       COALESCE(r.refund_amt, 0)       AS refund_amt,
       COALESCE(d.declines, 0)         AS declines
FROM spine s
LEFT JOIN tx_d t USING (merchant_id, day)
LEFT JOIN cb_d c USING (merchant_id, day)
LEFT JOIN rf_d r USING (merchant_id, day)
LEFT JOIN dc_d d USING (merchant_id, day);

ALTER TABLE merchant_daily_metrics ADD PRIMARY KEY (merchant_id, day);
ANALYZE merchant_daily_metrics;