# Data Dictionary — SpendWise Analytics

This document describes every table and column in `data/spendwise.db` (`sql/schema.sql`).

---

## 1. `profiles`
Stores independent financial profiles so records never mix accidentally.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `profile_id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique profile identifier |
| `profile_name` | TEXT | NOT NULL, UNIQUE | Display name (e.g., `Student`, `Working Professional`) |
| `financial_stage` | TEXT | NOT NULL, CHECK | `Student`, `Working Professional`, or `Other` |
| `currency` | TEXT | NOT NULL, DEFAULT `'INR'` | ISO currency code |
| `description` | TEXT | DEFAULT `''` | Profile overview description |
| `is_default` | INTEGER | CHECK (0, 1) | `1` for built-in default profile |
| `created_at` | TEXT | NOT NULL | UTC creation timestamp |

---

## 2. `categories`
Canonical income and expense category lookup table with spending classification metadata.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `category_id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique category ID |
| `category_name` | TEXT | NOT NULL | Canonical label (e.g., `Food`, `College Fees`, `Rent`) |
| `category_type` | TEXT | NOT NULL, CHECK | `Income` or `Expense` |
| `spending_class` | TEXT | NOT NULL, CHECK | `Income`, `Essential`, `Discretionary`, or `Savings` |
| `financial_stage` | TEXT | NOT NULL, CHECK | `Student`, `Working Professional`, `Both`, or `Other` |
| `description` | TEXT | DEFAULT `''` | Short category definition |

Unique constraint: `(category_name, category_type)`.

---

## 3. `transactions`
Core fact table storing both synthetic sample and user-entered transactions.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `transaction_id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique transaction ID |
| `profile_id` | INTEGER | NOT NULL, FK → `profiles` | Strict owner profile (`ON DELETE CASCADE`) |
| `category_id` | INTEGER | FK → `categories` | Normalized category link (`ON DELETE SET NULL`) |
| `date` | TEXT | NOT NULL | Transaction date in ISO format (`YYYY-MM-DD`) |
| `description` | TEXT | NOT NULL | Merchant or narration text |
| `category` | TEXT | NOT NULL | Canonical category name |
| `amount` | REAL | NOT NULL, CHECK (`> 0`) | Strictly positive transaction value |
| `transaction_type` | TEXT | NOT NULL, CHECK | `Income` or `Expense` |
| `payment_method` | TEXT | NOT NULL | `UPI`, `Debit Card`, `Credit Card`, `Bank Transfer`, `Net Banking`, `Cash` |
| `financial_stage` | TEXT | NOT NULL | Stage snapshot of the owning profile |
| `notes` | TEXT | DEFAULT `''` | Optional non-sensitive notes |
| `is_sample` | INTEGER | NOT NULL, CHECK (0, 1) | `1` = synthetic demo data; `0` = user-entered/imported |
| `data_source` | TEXT | NOT NULL, CHECK | `synthetic_sample`, `manual`, `csv_import`, or `excel_import` |
| `import_batch_id` | TEXT | NULLABLE | Links imported rows to `import_logs.batch_id` |
| `created_at` | TEXT | NOT NULL | Insert timestamp |
| `updated_at` | TEXT | NOT NULL | Last update timestamp |

---

## 4. `budgets`
Monthly category-level planned spending targets scoped per profile.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `budget_id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique budget row ID |
| `profile_id` | INTEGER | NOT NULL, FK → `profiles` | Strict owner profile (`ON DELETE CASCADE`) |
| `category_id` | INTEGER | FK → `categories` | Linked category ID |
| `category` | TEXT | NOT NULL | Expense category name |
| `month` | TEXT | NOT NULL | ISO month string (`YYYY-MM`) |
| `monthly_budget` | REAL | NOT NULL, CHECK (`> 0`) | Planned spending limit |
| `notes` | TEXT | DEFAULT `''` | Optional budget notes |
| `is_sample` | INTEGER | CHECK (0, 1) | `1` for synthetic seeded budget |
| `created_at` | TEXT | NOT NULL | Insert timestamp |
| `updated_at` | TEXT | NOT NULL | Last update timestamp |

Unique constraint: `(profile_id, category, month)`.

---

## 5. `import_logs`
Audit trail tracking every uploaded CSV/Excel file and its Pandas cleaning report.

| Column | Type | Description |
|---|---|---|
| `batch_id` | TEXT (PK) | Unique import batch identifier |
| `profile_id` | INTEGER (FK) | Profile that received the import |
| `original_filename` | TEXT | Uploaded file name |
| `raw_file_path` | TEXT | Path to untouched raw copy in `data/raw/` |
| `processed_file_path` | TEXT | Path to cleaned CSV in `data/processed/` |
| `rows_raw` | INTEGER | Row count before cleaning |
| `rows_clean` | INTEGER | Valid row count inserted |
| `rows_dropped` | INTEGER | Invalid rows rejected |
| `duplicates_removed` | INTEGER | Exact duplicates removed |
| `missing_values_handled` | INTEGER | Missing category/payment/stage values filled |
| `imported_at` | TEXT | Import timestamp |
