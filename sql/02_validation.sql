-- 1. Row counts: these should match your CSVs
SELECT 'merchants' AS tbl, COUNT(*) FROM merchants          -- expect 693
UNION ALL SELECT 'transactions', COUNT(*) FROM transactions  -- expect 1,852,394
UNION ALL SELECT 'chargebacks',  COUNT(*) FROM chargebacks   -- expect 11,128
UNION ALL SELECT 'refunds',      COUNT(*) FROM refunds       -- expect 65,596
UNION ALL SELECT 'declines',     COUNT(*) FROM declines      -- expect 87,100
UNION ALL SELECT 'merchant_labels', COUNT(*) FROM merchant_labels;  -- expect 693

-- 2. Date range: expect 2019-01-01 to 2020-12-31
SELECT MIN(trans_ts), MAX(trans_ts) FROM transactions;

-- 3. Fraud total: expect 9,651
SELECT SUM(is_fraud) FROM transactions;

-- 4. Merchants with no transactions (expect 0)
SELECT COUNT(*) FROM merchants m
LEFT JOIN transactions t ON t.merchant_id = m.merchant_id
WHERE t.trans_num IS NULL;

-- 5. Chargeback and merchant consistency (expect 0)
-- the merchant on a chargeback should match the merchant on the original sale
SELECT COUNT(*) FROM chargebacks c
JOIN transactions t USING (trans_num)
WHERE c.merchant_id <> t.merchant_id;

-- 6. Chargeback must come after the sale (expect 0)
SELECT COUNT(*) FROM chargebacks c
JOIN transactions t USING (trans_num)
WHERE c.chargeback_ts <= t.trans_ts;

-- 7. Planted merchants (expect 15 and 10, rest normal)
SELECT planted_risk_type, COUNT(*) FROM merchant_labels GROUP BY 1;