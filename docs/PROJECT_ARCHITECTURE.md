# Project Architecture — SpendWise Analytics

## High-Level System Flow

```mermaid
flowchart LR
    U["User (Browser / Streamlit UI)"] --> S["Sidebar Profile Selector\n(Student | Working Professional | Custom)"]
    CSV["User CSV / Excel Uploads"] --> RAW["data/raw/ (Untouched Original)"]
    CSV --> CLN["src/data_cleaning.py\n(Pandas Validation & Normalization)"]
    CLN --> PROC["data/processed/ (Cleaned CSV)"]
    CLN --> DB["SQLite: data/spendwise.db\n(profiles, categories, transactions, budgets, import_logs)"]
    GEN["src/sample_data.py\n(Synthetic 12-Mo Generator)"] --> DB
    S --> DB
    DB --> ANA["src/analysis.py + src/budget.py\nsrc/anomaly_detection.py + src/insights.py"]
    ANA --> VIZ["src/visualizations.py\n(Plotly, Matplotlib, Seaborn)"]
    ANA --> EXP1["src/excel_handler.py (.xlsx)"]
    ANA --> EXP2["src/report_generator.py (.pdf)"]
    ANA --> EXP3["src/powerbi_export.py (powerbi_export/*.csv)"]
```

## Relational Database Schema (ER Diagram)

```mermaid
erDiagram
    PROFILES ||--o{ TRANSACTIONS : "owns (profile_id)"
    PROFILES ||--o{ BUDGETS : "owns (profile_id)"
    PROFILES ||--o{ IMPORT_LOGS : "tracks (profile_id)"
    CATEGORIES ||--o{ TRANSACTIONS : "classifies (category_id)"
    CATEGORIES ||--o{ BUDGETS : "classifies (category_id)"

    PROFILES {
        int profile_id PK
        text profile_name UK
        text financial_stage
        text currency
        int is_default
    }
    CATEGORIES {
        int category_id PK
        text category_name
        text category_type
        text spending_class
        text financial_stage
    }
    TRANSACTIONS {
        int transaction_id PK
        int profile_id FK
        int category_id FK
        text date
        text description
        text category
        real amount
        text transaction_type
        text payment_method
        int is_sample
        text data_source
    }
    BUDGETS {
        int budget_id PK
        int profile_id FK
        int category_id FK
        text category
        text month
        real monthly_budget
        int is_sample
    }
    IMPORT_LOGS {
        text batch_id PK
        int profile_id FK
        text original_filename
        text raw_file_path
        int rows_raw
        int rows_clean
        int rows_dropped
        int duplicates_removed
    }
```

## Design Principles

1. **Strict Profile Isolation:** Every database read/write helper requires `profile_id` explicitly so Student and Working Professional records never leak into one another.
2. **Separation of Concerns:** UI pages (`pages/*.py`) contain zero raw SQL or Pandas math; all business logic resides in `src/`.
3. **Raw Data Immutability:** Uploaded files are written byte-for-byte to `data/raw/` before cleaning runs.
4. **Honest & Transparent Analytics:** Zero LLM claims or fabricated numbers; every insight and outlier flag traces directly to documented Python formulas.
5. **Extensibility:** Adding a new persona (e.g., `Freelancer` or `Household`) requires only inserting a row into `profiles`—zero schema or code changes needed.
