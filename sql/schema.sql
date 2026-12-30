-- =============================================================================
-- SPENDWISE ANALYTICS — NORMALIZED RELATIONAL DATABASE SCHEMA (SQLite 3)
-- =============================================================================
-- Design Highlights:
--   1. Multi-profile isolation via `profiles` table and foreign key `profile_id`
--      on both `transactions` and `budgets`.
--   2. Normalized `categories` lookup table with spending classification
--      ('Income', 'Essential', 'Discretionary', 'Savings').
--   3. Strict CHECK constraints to prevent invalid transaction types, negative
--      or zero amounts, and unrecognized data sources.
--   4. Explicit `is_sample` and `data_source` flags distinguishing synthetic
--      demo records from user-entered / imported transactions.
--   5. `import_logs` audit table preserving raw file paths and before/after
--      data quality metrics for every CSV/Excel import.
--   6. Composite indexes for fast profile-scoped date and category queries.
-- =============================================================================

PRAGMA foreign_keys = ON;

-- -----------------------------------------------------------------------------
-- 1. PROFILES
-- Represents independent financial personas (Student, Working Professional,
-- and any additional profiles added later by the user).
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS profiles (
    profile_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_name    TEXT    NOT NULL UNIQUE,
    financial_stage TEXT    NOT NULL CHECK (financial_stage IN ('Student', 'Working Professional', 'Other')),
    currency        TEXT    NOT NULL DEFAULT 'INR',
    description     TEXT    DEFAULT '',
    is_default      INTEGER NOT NULL DEFAULT 0 CHECK (is_default IN (0, 1)),
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- -----------------------------------------------------------------------------
-- 2. CATEGORIES
-- Canonical income/expense category master table with spending class metadata.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS categories (
    category_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name   TEXT    NOT NULL,
    category_type   TEXT    NOT NULL CHECK (category_type IN ('Income', 'Expense')),
    spending_class  TEXT    NOT NULL CHECK (spending_class IN ('Income', 'Essential', 'Discretionary', 'Savings')),
    financial_stage TEXT    NOT NULL DEFAULT 'Both' CHECK (financial_stage IN ('Student', 'Working Professional', 'Both', 'Other')),
    description     TEXT    DEFAULT '',
    UNIQUE (category_name, category_type)
);

-- -----------------------------------------------------------------------------
-- 3. TRANSACTIONS
-- Core fact table linked strictly to a profile via `profile_id`.
-- `category` is stored alongside `category_id` for readable exports & fallback.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id       INTEGER NOT NULL,
    category_id      INTEGER,
    date             TEXT    NOT NULL,   -- ISO-8601 format: YYYY-MM-DD
    description      TEXT    NOT NULL,
    category         TEXT    NOT NULL,
    amount           REAL    NOT NULL CHECK (amount > 0),
    transaction_type TEXT    NOT NULL CHECK (transaction_type IN ('Income', 'Expense')),
    payment_method   TEXT    NOT NULL,
    financial_stage  TEXT    NOT NULL,
    notes            TEXT    DEFAULT '',
    is_sample        INTEGER NOT NULL DEFAULT 0 CHECK (is_sample IN (0, 1)),
    data_source      TEXT    NOT NULL DEFAULT 'manual'
                             CHECK (data_source IN ('synthetic_sample', 'manual', 'csv_import', 'excel_import')),
    import_batch_id  TEXT,
    created_at       TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at       TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (profile_id)  REFERENCES profiles (profile_id)   ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories (category_id) ON DELETE SET NULL
);

-- -----------------------------------------------------------------------------
-- 4. BUDGETS
-- Monthly category-level planned budgets scoped strictly to `profile_id`.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS budgets (
    budget_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id     INTEGER NOT NULL,
    category_id    INTEGER,
    category       TEXT    NOT NULL,
    month          TEXT    NOT NULL,     -- ISO-8601 month format: YYYY-MM
    monthly_budget REAL    NOT NULL CHECK (monthly_budget > 0),
    notes          TEXT    DEFAULT '',
    is_sample      INTEGER NOT NULL DEFAULT 0 CHECK (is_sample IN (0, 1)),
    created_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (profile_id, category, month),
    FOREIGN KEY (profile_id)  REFERENCES profiles (profile_id)   ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories (category_id) ON DELETE SET NULL
);

-- -----------------------------------------------------------------------------
-- 5. IMPORT LOGS
-- Audit trail of every raw CSV/Excel upload and its data cleaning summary.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS import_logs (
    batch_id               TEXT    PRIMARY KEY,
    profile_id             INTEGER NOT NULL,
    original_filename      TEXT    NOT NULL,
    raw_file_path          TEXT    NOT NULL,
    processed_file_path    TEXT,
    rows_raw               INTEGER NOT NULL DEFAULT 0,
    rows_clean             INTEGER NOT NULL DEFAULT 0,
    rows_dropped           INTEGER NOT NULL DEFAULT 0,
    duplicates_removed     INTEGER NOT NULL DEFAULT 0,
    missing_values_handled INTEGER NOT NULL DEFAULT 0,
    imported_at            TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (profile_id) REFERENCES profiles (profile_id) ON DELETE CASCADE
);

-- -----------------------------------------------------------------------------
-- PERFORMANCE INDEXES
-- Accelerate profile-filtered time series and category aggregations.
-- -----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_txn_profile_date
    ON transactions (profile_id, date);

CREATE INDEX IF NOT EXISTS idx_txn_profile_category
    ON transactions (profile_id, category);

CREATE INDEX IF NOT EXISTS idx_txn_profile_type
    ON transactions (profile_id, transaction_type);

CREATE INDEX IF NOT EXISTS idx_txn_profile_sample
    ON transactions (profile_id, is_sample);

CREATE INDEX IF NOT EXISTS idx_budget_profile_month
    ON budgets (profile_id, month);
