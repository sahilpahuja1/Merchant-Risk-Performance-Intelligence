DROP TABLE IF EXISTS merchant_peer_snapshot;

CREATE TABLE merchant_peer_snapshot AS
WITH snap AS (
    SELECT r.merchant_id, m.category, m.region,
           r.txn_90, r.cb_90, r.dc_90,
           r.cb_rate_90, r.rf_rate_90, r.dc_rate_90,
           r.cb_rate_90 - r.cb_rate_base AS cb_change_pp,
           r.dc_rate_90 - r.dc_rate_base AS dc_change_pp,
           r.tpv_change_30_pct
    FROM merchant_rolling r
    JOIN merchants m USING (merchant_id)
    WHERE r.day = '2020-11-16'      -- last day with fully arrived chargebacks
      AND r.days_history >= 270     -- enough history for the baseline
      AND r.txn_90 >= 100           -- minimum volume
),
peers AS (
    SELECT s.*,
           AVG(cb_rate_90)         OVER c AS cb_peer_avg,
           STDDEV_SAMP(cb_rate_90) OVER c AS cb_peer_sd,
           AVG(dc_rate_90)         OVER c AS dc_peer_avg,
           STDDEV_SAMP(dc_rate_90) OVER c AS dc_peer_sd,
           PERCENT_RANK() OVER (PARTITION BY category ORDER BY cb_rate_90) AS cb_pctile,
           PERCENT_RANK() OVER (PARTITION BY category ORDER BY dc_rate_90) AS dc_pctile
    FROM snap s
    WINDOW c AS (PARTITION BY category)
)
SELECT p.*,
       (cb_rate_90 - cb_peer_avg) / NULLIF(cb_peer_sd, 0) AS cb_z,
       (dc_rate_90 - dc_peer_avg) / NULLIF(dc_peer_sd, 0) AS dc_z
FROM peers p;

ALTER TABLE merchant_peer_snapshot ADD PRIMARY KEY (merchant_id);


--validation queries:
-- 1. One row per merchant, nobody lost (expect about 693)
SELECT COUNT(*) FROM merchant_peer_snapshot;

-- 2. Sanity: z-scores should average about 0 inside each category
SELECT category, COUNT(*) AS merchants,
       ROUND(AVG(cb_z)::numeric, 2) AS avg_z,
       ROUND(AVG(cb_rate_90)::numeric, 2) AS avg_cb_rate
FROM merchant_peer_snapshot GROUP BY 1 ORDER BY 4 DESC;

-- 3. Worse than peers AND worse than their own past (the strongest signal)
SELECT merchant_id, category, cb_90, txn_90,
       ROUND(cb_rate_90::numeric, 2)   AS cb_rate_90,
       ROUND(cb_peer_avg::numeric, 2)  AS peer_avg,
       ROUND(cb_z::numeric, 1)         AS z,
       ROUND(cb_pctile::numeric, 2)    AS pctile,
       ROUND(cb_change_pp::numeric, 2) AS change_vs_own_past
FROM merchant_peer_snapshot
WHERE cb_90 >= 5 AND cb_z >= 2 AND cb_change_pp > 0
ORDER BY cb_z DESC
LIMIT 20;

-- 4. Same idea for declines
SELECT merchant_id, category, dc_90,
       ROUND(dc_rate_90::numeric, 2)   AS dc_rate_90,
       ROUND(dc_peer_avg::numeric, 2)  AS peer_avg,
       ROUND(dc_z::numeric, 1)         AS z,
       ROUND(dc_change_pp::numeric, 2) AS change_vs_own_past
FROM merchant_peer_snapshot
WHERE dc_90 >= 5 AND dc_z >= 2 AND dc_change_pp > 0
ORDER BY dc_z DESC
LIMIT 20;