DROP TABLE IF EXISTS merchant_labels, declines, refunds, chargebacks, transactions, merchants CASCADE;

CREATE TABLE merchants (
    merchant_id      INT PRIMARY KEY,
    merchant         TEXT NOT NULL,
    category         TEXT NOT NULL,
    region           TEXT NOT NULL,
    onboarding_date  DATE NOT NULL,
    mdr_pct          NUMERIC(4,2) NOT NULL
);

CREATE TABLE transactions (
    trans_num    TEXT PRIMARY KEY,
    trans_ts     TIMESTAMP NOT NULL,
    card_id      TEXT NOT NULL,
    merchant_id  INT NOT NULL REFERENCES merchants(merchant_id),
    amt          NUMERIC(10,2) NOT NULL,
    state        TEXT,
    city_pop     INT,
    merch_lat    DOUBLE PRECISION,
    merch_long   DOUBLE PRECISION,
    is_fraud     SMALLINT NOT NULL
);

CREATE TABLE chargebacks (
    trans_num       TEXT PRIMARY KEY REFERENCES transactions(trans_num),
    merchant_id     INT NOT NULL REFERENCES merchants(merchant_id),
    chargeback_ts   TIMESTAMP NOT NULL,
    chargeback_amt  NUMERIC(10,2) NOT NULL,
    reason          TEXT NOT NULL
);

CREATE TABLE refunds (
    trans_num    TEXT PRIMARY KEY REFERENCES transactions(trans_num),
    merchant_id  INT NOT NULL REFERENCES merchants(merchant_id),
    refund_ts    TIMESTAMP NOT NULL,
    refund_amt   NUMERIC(10,2) NOT NULL
);

CREATE TABLE declines (
    decline_id      BIGSERIAL PRIMARY KEY,
    merchant_id     INT NOT NULL REFERENCES merchants(merchant_id),
    attempt_ts      TIMESTAMP NOT NULL,
    attempt_amt     NUMERIC(10,2) NOT NULL,
    decline_reason  TEXT NOT NULL
);

-- The answer key lives in its own table. Use it only to evaluate, never to score.
CREATE TABLE merchant_labels (
    merchant_id        INT PRIMARY KEY REFERENCES merchants(merchant_id),
    planted_risk_type  TEXT NOT NULL,
    onset_date         DATE
);