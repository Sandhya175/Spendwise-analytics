# SpendWise Analytics — Personal Finance & Expense Intelligence System

An end-to-end, portfolio-quality **Python Data Analytics** platform built to help **Students** and **Working Professionals** analyze their income, consumption expenses, savings, budgets, and spending behaviour with **strict multi-profile isolation**.

> **Portfolio Focus:** Designed to demonstrate practical **Fresher Data Analyst** competencies across Python, Pandas, NumPy, SQLite, SQL (CTEs, JOINs, Window Functions), Data Cleaning, EDA, Statistical Outlier Detection (IQR), Visualization (Plotly, Matplotlib, Seaborn), Excel automation (OpenPyXL), PDF reporting (ReportLab), and Power BI integration.

---

## Problem Statement

Personal bank statements and expense logs are often scattered, inconsistently formatted, and hard to interpret. Students and working professionals also have completely different financial structures—mixing a student's pocket money and semester fees with a salaried professional's rent and SIP investments produces misleading insights.

**SpendWise Analytics** solves this by delivering an offline, modular analytics platform with independent profiles, automated data cleaning, SQL-backed reporting, transparent statistical analysis, and BI-ready exports.

## Project Objectives

1. Maintain strictly isolated financial records for **Student** and **Working Professional** profiles (extensible to additional profiles).
2. Clean and validate messy CSV/Excel transaction imports while preserving the original raw files untouched.
3. Compute accurate financial KPIs, monthly/yearly trends, MoM growth, savings rates, and spending patterns.
4. Track monthly budgets with proactive **80% warning** and **100% exceeded** alerts.
5. Identify recurring expenses and statistically high expenses using **Tukey's IQR Fence method**.
6. Generate downloadable **PDF**, **multi-sheet Excel (.xlsx)**, and **Power BI-compatible CSV** outputs.

---

## Key Features

- **Multi-Profile Architecture:** Independent `Student` and `Working Professional` profiles (plus UI support to add more profiles) linked via `profile_id` foreign keys.
- **Dashboard / Financial Overview:** Dark navy & violet themed KPI cards, Income vs. Expenses trend, category donut chart, monthly expense comparison, and recent ledger with date/stage/category filters.
- **Transaction Management:** Full CRUD (Add, Edit, Delete), search, filtering, and CSV/Excel exports.
- **Data Import & Preservation:** Upload `.csv` or `.xlsx` files; raw originals are saved verbatim in `data/raw/`, cleaned separately, and tracked in an `import_logs` audit table.
- **Data Cleaning Lab:** Pandas pipeline handling missing values, duplicates, flexible date parsing, category/payment synonym normalization, numeric sanitization, negative-amount rejection, and before/after quality metrics.
- **Exploratory Data Analysis:** Monthly/yearly summaries, MoM growth %, 3-month moving average savings rate, weekday vs. weekend comparison, payment method mix, Seaborn category-month heatmap, and distribution/boxplot analysis.
- **Budget Management:** Monthly category budgets with planned vs. actual variance, utilization %, overspending amounts, unbudgeted spending detection, and 80%/100% alerts.
- **Rule-Based Financial Insights Engine:** Plain-English, deterministic Python insights grounded directly in filtered transaction data (zero LLM fabrication).
- **SQL Analytics Workbench:** 17 documented SQLite analytical queries demonstrating `SELECT`, `WHERE`, `GROUP BY`, `ORDER BY`, `JOIN`, `CASE WHEN`, subqueries, CTEs, and Window Functions (`LAG`, `RANK`, cumulative `SUM() OVER`).
- **Excel, PDF & Power BI Exports:** Styled 5-sheet Excel workbooks, ReportLab PDF reports with embedded Matplotlib charts, and 5 star-schema-friendly CSVs in `powerbi_export/`.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ (built & tested on Python 3.13) |
| Data Wrangling | Pandas, NumPy |
| Database & SQL | SQLite 3, SQL |
| Interactive App | Streamlit (Multipage) |
| Visualization | Plotly, Matplotlib, Seaborn |
| Excel & PDF | OpenPyXL, ReportLab |
| BI Integration | Power BI-compatible CSV exports |
| Testing | Pytest |

---

## Project Architecture & Database Design

See [PROJECT_ARCHITECTURE.md](docs/PROJECT_ARCHITECTURE.md) and [DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) for full details.

```text
spendwise-analytics/
├── app.py                     # Main Streamlit entry point
├── config.py                  # Paths, theme palette, categories & thresholds
├── requirements.txt
├── .streamlit/config.toml     # Dark navy & violet theme settings
├── pages/                     # 10 multipage Streamlit modules
├── src/                       # Modular Python backend (13 modules)
├── sql/
│   ├── schema.sql             # Normalized schema with PK/FK/CHECK constraints
│   └── analysis_queries.sql   # 17 documented analytical SQL queries
├── data/
│   ├── raw/                   # Untouched original uploaded files
│   ├── sample/                # Synthetic sample CSVs + messy demo CSV
│   └── processed/             # Cleaned import artifacts
├── powerbi_export/            # 5 clean Power BI-ready CSV exports
├── reports/                   # Generated PDF & Excel reports
├── tests/                     # Pytest unit & integration tests
└── docs/                      # Architecture, Methodology, Data Dictionary & Power BI Guide
```

### Normalized SQLite Tables

- `profiles` — Independent personas (`Student`, `Working Professional`, or user-created)
- `categories` — Canonical income/expense lookup table with `spending_class` (`Income`, `Essential`, `Discretionary`, `Savings`)
- `transactions` — Fact table with `profile_id` FK, `category_id` FK, `is_sample`, `data_source`, and `import_batch_id`
- `budgets` — Monthly planned budgets linked by `profile_id` FK with `UNIQUE(profile_id, category, month)`
- `import_logs` — Audit trail preserving raw file locations and before/after quality metrics

---

## Analytical Methodology

Full formulas and edge-case rules are documented in [METHODOLOGY.md](docs/METHODOLOGY.md):
- **Consumption Expenses vs. Savings Transfers:** Transactions categorized as `Savings` (e.g., Mutual Fund SIPs) are tracked separately so transfers into investments are never double-counted as consumption spending.
- **Net Savings** = `Total Income − Consumption Expenses`
- **Savings Rate (%)** = `(Net Savings ÷ Total Income) × 100`
- **MoM Expense Growth (%)** = `((Current − Previous) ÷ Previous) × 100`
- **High-Expense Outliers:** Tukey's IQR Upper Fence (`Q3 + k × IQR`, default `k = 1.5`).

---

## Screenshots

*(Run the app locally and add screenshots of Dashboard, Expense Analysis, Budget Management, and SQL Analytics into `assets/` before publishing to GitHub.)*

---

## Installation & Running Locally (Windows PowerShell)

```powershell
# 1. Create a virtual environment using Python 3.11+ (e.g. Python 3.13)
py -3.13 -m venv .venv

# 2. Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4. (Optional) Generate/reset synthetic sample data & Power BI CSVs
python -m src.sample_data

# 5. Run the automated test suite
pytest -v

# 6. Launch the Streamlit dashboard
streamlit run app.py
```

---

## How to Import Your Own Transaction Data

1. Open **3 Data Import** in the sidebar.
2. Download the **Clean CSV Template** (or test with `messy_sample_for_cleaning_demo.csv`).
3. Ensure columns include `date`, `description`, `category`, `amount`, `transaction_type` (`Income` or `Expense`). Optional: `payment_method`, `financial_stage`, `notes`.
4. Upload the `.csv` or `.xlsx` file, review the before/after cleaning metrics, and click **Import**.
5. Switch **Data Scope** in the sidebar to **User-Entered / Imported** to isolate your real records from synthetic sample data.

---

## Power BI Integration

Pre-generated CSV datasets live in `powerbi_export/`:
- `transactions.csv`
- `monthly_summary.csv`
- `category_summary.csv`
- `budget_performance.csv`
- `savings_summary.csv`

Follow the step-by-step instructions, relationship diagram, and ready-to-paste DAX measures in [docs/POWER_BI_GUIDE.md](docs/POWER_BI_GUIDE.md). *(Note: No binary `.pbix` file is shipped; users import these CSVs directly into Power BI Desktop.)*

---

## Privacy & Synthetic Data Statement

- **Synthetic Data Disclosure:** The pre-loaded 12-month Student and Working Professional datasets are **100% synthetic** and explicitly flagged with `is_sample = 1` and `data_source = 'synthetic_sample'`. They are strictly for testing, learning, and portfolio demonstration and must **not** be presented as real personal financial records.
- **Privacy Guarantee:** SpendWise Analytics operates locally with SQLite. It does **not** connect to bank APIs, transmit data externally, or request card numbers, bank credentials, UPI PINs, or sensitive PII.

---

## Future Improvements

- Multi-currency conversion & exchange-rate lookup.
- Scheduled automated backups of SQLite database.
- Native `.pbix` Power BI template accompanying the CSV bundle.
- Goal-based savings tracker (e.g., emergency fund, laptop fund, tuition reserve).
- Role-aware PIN lock for shared local machines.
