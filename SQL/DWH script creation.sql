CREATE SCHEMA IF NOT EXISTS main;

-- Dimension Tables
CREATE TABLE IF NOT EXISTS main.dim_customers (
    customer_id INTEGER PRIMARY KEY,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    phone VARCHAR(50),
    email VARCHAR(255),
    address VARCHAR(255),
    join_date DATE
);

CREATE TABLE IF NOT EXISTS main.dim_accounts (
    account_id INTEGER PRIMARY KEY,
    account_type VARCHAR(50),
    balance FLOAT,
    created_date DATE
);

CREATE TABLE IF NOT EXISTS main.dim_transactions (
    transaction_id INTEGER PRIMARY KEY,
    transaction_type VARCHAR(50),
    amount FLOAT,
    transaction_date DATE
);

CREATE TABLE IF NOT EXISTS main.dim_loans (
    loan_id INTEGER PRIMARY KEY,
    loan_type VARCHAR(50),
    loan_amount FLOAT,
    interest_rate FLOAT,
    loan_start_date DATE,
    loan_end_date DATE
);

CREATE TABLE IF NOT EXISTS main.dim_cards (
    card_id INTEGER PRIMARY KEY,
    card_type VARCHAR(50),
    card_number VARCHAR(50),
    issued_date DATE,
    expiration_date DATE
);

CREATE TABLE IF NOT EXISTS main.dim_support_calls (
    call_id INTEGER PRIMARY KEY,
    call_date DATE,
    issue_type VARCHAR(255),
    resolved BOOLEAN
);

CREATE TABLE IF NOT EXISTS main.dim_time (
    date_id SERIAL PRIMARY KEY,
    full_date DATE NOT NULL,
    year INTEGER,
    month INTEGER,
    day INTEGER,
    day_of_week VARCHAR(10)
);

-- Fact Table
CREATE TABLE IF NOT EXISTS main.fact_financial (
    fact_id SERIAL PRIMARY KEY,
    customer_id INTEGER,
    account_id INTEGER,
    transaction_id INTEGER,
    loan_id INTEGER,
    card_id INTEGER,
    support_call_id INTEGER,
    time_id INTEGER,
    amount FLOAT,
    interest_amount FLOAT,
    call_duration FLOAT,
    transaction_count INTEGER,
    account_age_days INTEGER,
    support_call_frequency INTEGER,
    activity_type VARCHAR(50),
    status VARCHAR(50),
    FOREIGN KEY (customer_id) REFERENCES main.dim_customers (customer_id),
    FOREIGN KEY (account_id) REFERENCES main.dim_accounts (account_id),
    FOREIGN KEY (transaction_id) REFERENCES main.dim_transactions (transaction_id),
    FOREIGN KEY (loan_id) REFERENCES main.dim_loans (loan_id),
    FOREIGN KEY (card_id) REFERENCES main.dim_cards (card_id),
    FOREIGN KEY (support_call_id) REFERENCES main.dim_support_calls (call_id),
    FOREIGN KEY (time_id) REFERENCES main.dim_time (date_id)
);

-- Populate dim_time
INSERT INTO main.dim_time (full_date, year, month, day, day_of_week)
SELECT
    d AS full_date,
    EXTRACT(YEAR FROM d)::INTEGER AS year,
    EXTRACT(MONTH FROM d)::INTEGER AS month,
    EXTRACT(DAY FROM d)::INTEGER AS day,
    TO_CHAR(d, 'Day') AS day_of_week
FROM generate_series(
    CURRENT_DATE - INTERVAL '10 years',
    CURRENT_DATE,
    '1 day'::interval
) AS d;

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_dim_customers_customer_id ON main.dim_customers (customer_id);
CREATE INDEX IF NOT EXISTS idx_dim_accounts_account_id ON main.dim_accounts (account_id);
CREATE INDEX IF NOT EXISTS idx_dim_transactions_transaction_id ON main.dim_transactions (transaction_id);
CREATE INDEX IF NOT EXISTS idx_dim_loans_loan_id ON main.dim_loans (loan_id);
CREATE INDEX IF NOT EXISTS idx_dim_cards_card_id ON main.dim_cards (card_id);
CREATE INDEX IF NOT EXISTS idx_dim_support_calls_call_id ON main.dim_support_calls (call_id);
CREATE INDEX IF NOT EXISTS idx_dim_time_date_id ON main.dim_time (date_id);
CREATE INDEX IF NOT EXISTS idx_fact_financial_customer_id ON main.fact_financial (customer_id);
CREATE INDEX IF NOT EXISTS idx_fact_financial_account_id ON main.fact_financial (account_id);
CREATE INDEX IF NOT EXISTS idx_fact_financial_time_id ON main.fact_financial (time_id);