# Analytical Methodology — SpendWise Analytics

This document explains every core calculation and statistical rule used across the Python modules, SQL queries, Excel workbooks, PDF reports, and Power BI DAX measures.

---

## 1. Accounting Treatment of Income, Consumption & Savings Transfers

- **Total Income:** Sum of `amount` where `transaction_type = 'Income'`.
- **Allocated Savings Transfers:** Sum of `amount` where `category = 'Savings'` (e.g., SIPs, FDs, emergency fund transfers). Stored with `transaction_type = 'Expense'` to satisfy the strict two-type schema, **but excluded from Consumption Expenses** so moving money to investments is never miscounted as spending.
- **Consumption Expenses (`total_expenses`):** Sum of `amount` where `transaction_type = 'Expense'` AND `category <> 'Savings'`.
- **Net Savings:**
  $$\text{Net Savings} = \text{Total Income} - \text{Consumption Expenses}$$
- **Unallocated Cash:**
  $$\text{Unallocated Cash} = \text{Net Savings} - \text{Allocated Savings Transfers}$$
- **Savings Rate (%):**
  $$\text{Savings Rate} = \begin{cases} \dfrac{\text{Net Savings}}{\text{Total Income}} \times 100, & \text{if Total Income} > 0 \\ 0, & \text{otherwise} \end{cases}$$

---

## 2. Month-over-Month (MoM) Expense Growth

$$\text{MoM Growth (\%)} = \frac{E_t - E_{t-1}}{E_{t-1}} \times 100$$

Computed in Pandas via `.shift(1)` and in SQLite via the `LAG()` window function. Returns `NULL`/`NaN` for the first available month or when the previous month had zero spending.

---

## 3. Budget Variance & Utilization Thresholds

For each `(profile_id, category, month)` budget entry:
- **Remaining Budget** = `Planned Budget − Actual Spent`
- **Utilization (%)** = `(Actual Spent ÷ Planned Budget) × 100`
- **Overspend Amount** = `max(Actual Spent − Planned Budget, 0)`
- **Alert Status:**
  - `Healthy` → Utilization `< 80%`
  - `Warning` → `80% ≤ Utilization ≤ 100%`
  - `Exceeded` → Utilization `> 100%`

---

## 4. Recurring Expense Identification

Implemented in `src/anomaly_detection.py`:
1. Group expense transactions (including SIP/Savings transfers) by `(lower(trim(description)), category)`.
2. Count distinct calendar months (`months_observed`).
3. Measure amount consistency using the **Coefficient of Variation**:
   $$\text{CV} = \frac{\sigma}{\mu}$$
4. A commitment is flagged as recurring if `months_observed >= min_months` (default `2`) **AND** `CV <= 0.30`.

---

## 5. Statistical High-Expense Detection (Tukey's IQR Method)

Implemented in `src/anomaly_detection.py`:
- Sort consumption expense amounts and compute quartiles:
  - $Q_1$ = 25th percentile
  - $Q_3$ = 75th percentile
  - $\text{IQR} = Q_3 - Q_1$
- Upper Fence:
  $$\text{Upper Fence} = Q_3 + k \times \text{IQR}$$
  - Default $k = 1.5$ (standard outlier fence)
  - Optional $k = 3.0$ (extreme outlier fence)
- Two modes supported:
  - **Global Mode:** Single fence across all consumption expenses.
  - **Category Mode:** Independent fence per category with at least 5 transactions.
- Normal purchases below the upper fence are **not** labeled as anomalies.

---

## 6. Essential vs. Discretionary Classification

Each category in `categories` carries a `spending_class`:
- **Essential:** `College Fees`, `Stationery`, `Mobile Recharge`, `Travel`, `Food`, `Healthcare`, `Rent`, `Groceries`, `Transport`, `Utilities`, `Education`
- **Discretionary:** `Shopping`, `Entertainment`, `Subscriptions`
- **Savings:** `Savings`
- **Income:** `Salary`, `Pocket Money`, `Part-time Income`, `Scholarship`, `Freelance Income`, `Bonus / Reimbursement`

---

## 7. Data Cleaning Rules

Implemented in `src/data_cleaning.py`:
1. Raw uploaded data is **preserved verbatim** in `data/raw/`.
2. Header aliases are normalized to canonical names (`date`, `description`, `category`, `amount`, `transaction_type`, `payment_method`, `financial_stage`, `notes`).
3. Dates are parsed with `format="mixed"` (with a `dayfirst=True` fallback for `DD/MM/YYYY` Indian exports) and converted to ISO `YYYY-MM-DD`.
4. Currency symbols (`₹`, `$`, `€`, `£`), commas, and prefixes (`INR`, `Rs.`) are stripped before numeric parsing.
5. Rows with invalid dates, missing descriptions, non-numeric or `<= 0` amounts, or invalid `transaction_type` values are **rejected** with explicit `error_reason` messages.
6. Exact duplicate valid rows are removed (keeping the first occurrence).
7. Category and payment-method synonyms (e.g., `swiggy` → `Food`, `gpay` → `UPI`) are mapped cleanly.
