# Power BI Integration Guide — SpendWise Analytics

This guide explains how to load SpendWise Analytics exports into **Power BI Desktop**, configure table relationships, build interactive dashboards, and paste reusable **DAX measures**.

> **Honesty Note:** SpendWise Analytics generates clean, Power BI-ready **CSV files** inside `powerbi_export/`. It does **not** automatically generate a proprietary binary `.pbix` file.

---

## 1. Exported CSV Files (`powerbi_export/`)

| File | Grain / Purpose | Key Columns |
|---|---|---|
| `transactions.csv` | One row per transaction (fact table) | `transaction_id`, `profile_id`, `profile_name`, `date`, `category`, `spending_class`, `amount`, `transaction_type`, `payment_method`, `is_sample` |
| `monthly_summary.csv` | One row per `(profile_id, month)` | `profile_id`, `month`, `total_income`, `total_expenses`, `allocated_savings`, `net_savings`, `savings_rate`, `mom_expense_growth_pct` |
| `category_summary.csv` | One row per `(profile_id, category)` | `profile_id`, `category`, `spending_class`, `total_amount`, `transaction_count`, `share_pct` |
| `budget_performance.csv` | One row per `(profile_id, month, category)` | `profile_id`, `month`, `category`, `planned_budget`, `actual_spent`, `remaining_budget`, `utilization_pct`, `status` |
| `savings_summary.csv` | One row per `(profile_id, month)` | `profile_id`, `month`, `net_savings`, `allocated_savings`, `savings_rate`, `cumulative_savings`, `rolling_3m_savings_rate` |

---

## 2. How to Import into Power BI Desktop

1. Open **Power BI Desktop**.
2. Click **Get Data → Text/CSV**.
3. Navigate to `<project-folder>\powerbi_export\` and select `transactions.csv`.
4. Verify File Origin = **65001: Unicode (UTF-8)** and Delimiter = **Comma**, then click **Transform Data** to confirm data types:
   - `date` → **Date**
   - `amount` → **Decimal Number**
   - `profile_id`, `transaction_id`, `is_sample` → **Whole Number**
5. Repeat **Get Data → Text/CSV** for the remaining 4 CSV files (`monthly_summary.csv`, `category_summary.csv`, `budget_performance.csv`, `savings_summary.csv`).
6. Click **Close & Apply**.

---

## 3. Recommended Star-Schema Model & Relationships

Create two lightweight dimension tables in **Power Query** or **DAX**:
1. **`Dim_Profile`** (derived from `DISTINCT` of `transactions[profile_id]` and `transactions[profile_name]`):
   ```dax
   Dim_Profile = DISTINCT(SELECTCOLUMNS(transactions, "profile_id", transactions[profile_id], "profile_name", transactions[profile_name]))
   ```
2. **`Dim_Date`** (calendar table spanning min to max transaction date):
   ```dax
   Dim_Date =
   ADDCOLUMNS(
       CALENDAR(MIN(transactions[date]), MAX(transactions[date])),
       "Year", YEAR([Date]),
       "Month", FORMAT([Date], "YYYY-MM"),
       "MonthName", FORMAT([Date], "MMM YYYY"),
       "Quarter", "Q" & QUARTER([Date]),
       "DayName", FORMAT([Date], "dddd"),
       "IsWeekend", IF(WEEKDAY([Date], 2) >= 6, "Weekend", "Weekday")
   )
   ```

**Suggested Relationships (1-to-Many, Single Direction):**
- `Dim_Profile[profile_id]` → `transactions[profile_id]`
- `Dim_Profile[profile_id]` → `monthly_summary[profile_id]`
- `Dim_Profile[profile_id]` → `category_summary[profile_id]`
- `Dim_Profile[profile_id]` → `budget_performance[profile_id]`
- `Dim_Profile[profile_id]` → `savings_summary[profile_id]`
- `Dim_Date[Date]` → `transactions[date]`

> Always place a **Profile Slicer (`Dim_Profile[profile_name]`)** on every report page so `Student` and `Working Professional` metrics are never accidentally summed together!

---

## 4. Essential DAX Measures

Create a dedicated `_Measures` table and add these formulas:

```dax
Total Income =
CALCULATE(
    SUM(transactions[amount]),
    transactions[transaction_type] = "Income"
)

Total Expenses =
CALCULATE(
    SUM(transactions[amount]),
    transactions[transaction_type] = "Expense",
    transactions[category] <> "Savings"
)

Allocated Savings =
CALCULATE(
    SUM(transactions[amount]),
    transactions[category] = "Savings"
)

Net Savings =
[Total Income] - [Total Expenses]

Savings Rate % =
DIVIDE([Net Savings], [Total Income], 0)

Avg Expense Transaction =
CALCULATE(
    AVERAGE(transactions[amount]),
    transactions[transaction_type] = "Expense",
    transactions[category] <> "Savings"
)

Total Planned Budget =
SUM(budget_performance[planned_budget])

Budget Utilization % =
DIVIDE([Total Expenses], [Total Planned Budget], 0)

Prev Month Expenses =
CALCULATE([Total Expenses], DATEADD(Dim_Date[Date], -1, MONTH))

MoM Expense Growth % =
DIVIDE([Total Expenses] - [Prev Month Expenses], [Prev Month Expenses], BLANK())
```

---

## 5. Recommended Dashboard Pages & Visuals

### Page 1: Executive Financial Overview
- **Top Slicers:** Profile (`Student` / `Working Professional`), Year/Month, Data Source (`is_sample`).
- **KPI Cards:** Total Income, Total Expenses, Net Savings, Savings Rate %, Avg Expense.
- **Visuals:**
  - Clustered Column + Line Chart: Monthly Income vs. Expenses + Net Savings.
  - Donut Chart: Spending by Category (`category_summary`).
  - Bar Chart: Essential vs. Discretionary spending (`spending_class`).

### Page 2: Budget & Variance Tracker
- **KPI Cards:** Total Planned Budget, Actual Spent, Budget Utilization %, Exceeded Categories Count.
- **Visuals:**
  - Clustered Bar Chart: Planned Budget vs. Actual Spent by Category.
  - Table with Conditional Formatting: Red (`>100%`), Amber (`80%–100%`), Green (`<80%`).

### Page 3: Spending Behaviour & Savings
- **Visuals:**
  - Line Chart: Monthly Savings Rate % vs. 3-Month Moving Average.
  - Area Chart: Cumulative Net Savings.
  - Bar Chart: Weekday vs. Weekend average ticket size & Payment Method mix.

---

## 6. How to Refresh Exported Data

1. Add, edit, or import new transactions inside the **SpendWise Analytics** Streamlit app.
2. Open **9 Reports → Power BI CSV Bundle** and click **Refresh `powerbi_export/` CSVs** (or run from PowerShell):
   ```powershell
   python -c "from src.powerbi_export import export_powerbi_bundle; export_powerbi_bundle()"
   ```
3. In Power BI Desktop, click **Home → Refresh**. All visuals and DAX measures update immediately.
