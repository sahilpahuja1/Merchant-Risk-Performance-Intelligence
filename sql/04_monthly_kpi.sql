CREATE TABLE merchant_monthly_kpi AS
WITH last_day AS (SELECT MAX(trans_ts)::date AS d FROM transactions),
m AS (
    SELECT merchant_id,
           date_trunc('month', day)::date AS month_start,
           SUM(txn_count)      AS txn_count,
           SUM(tpv)            AS tpv,
           SUM(chargebacks)    AS chargebacks,
           SUM(chargeback_amt) AS chargeback_amt,
           SUM(refunds)        AS refunds,
           SUM(refund_amt)     AS refund_amt,
           SUM(declines)       AS declines
    FROM merchant_daily_metrics
    GROUP BY 1, 2
)
SELECT m.*,
       ROUND(tpv / NULLIF(txn_count, 0), 2)                         AS avg_ticket,
       ROUND(100.0 * chargebacks / NULLIF(txn_count, 0), 3)         AS chargeback_rate_pct,
       ROUND(100.0 * refunds / NULLIF(txn_count, 0), 3)             AS refund_rate_pct,
       ROUND(100.0 * declines / NULLIF(txn_count + declines, 0), 3) AS decline_rate_pct,
       -- mature = every possible chargeback (up to 45 days after month end) has had time to arrive
       ((m.month_start + interval '1 month')::date - 1 + 45) <= l.d AS is_mature
FROM m CROSS JOIN last_day l;

ALTER TABLE merchant_monthly_kpi ADD PRIMARY KEY (merchant_id, month_start);