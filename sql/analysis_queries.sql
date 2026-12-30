-- =============================================================================
-- SPENDWISE ANALYTICS — 17 ANALYTICAL SQL QUERIES (SQLite 3)
-- =============================================================================
-- Header convention parsed by `pages/8_SQL_Analytics.py`:
--   each query begins with a marker tag (Title | Scope | Description)
--
-- Scope:
--   - profile-scoped : replaces :profile_id with active profile_id
--   - cross-profile  : compares Student vs. Working Professional side by side
--
-- Accounting Convention:
--   Transactions where category = 'Savings' represent allocated SIP/FD transfers
--   and are excluded from consumption expense sums to avoid double-counting.
-- =============================================================================

-- @query: 01. Monthly Expense Totals | profile-scoped | Aggregates monthly consumption expenses, count, and average ticket size using GROUP BY and ORDER BY.
SELECT
    strftime('%Y-%m', date) AS month,
    COUNT(*) AS expense_count,
    ROUND(SUM(amount), 2) AS total_expenses,
    ROUND(AVG(amount), 2) AS avg_expense,
    ROUND(MAX(amount), 2) AS largest_expense
FROM transactions
WHERE profile_id = :profile_id
  AND transaction_type = 'Expense'
  AND category <> 'Savings'
GROUP BY strftime('%Y-%m', date)
ORDER BY month ASC;

-- @query: 02. Category-Wise Expenditure & Share % | profile-scoped | Joins transactions with categories and uses a window function SUM() OVER () to compute each category's share of total spending.
SELECT
    t.category,
    COALESCE(c.spending_class, 'Discretionary') AS spending_class,
    COUNT(*) AS txn_count,
    ROUND(SUM(t.amount), 2) AS total_spent,
    ROUND(AVG(t.amount), 2) AS avg_spent,
    ROUND(100.0 * SUM(t.amount) / SUM(SUM(t.amount)) OVER (), 2) AS share_pct
FROM transactions t
LEFT JOIN categories c ON t.category_id = c.category_id
WHERE t.profile_id = :profile_id
  AND t.transaction_type = 'Expense'
  AND t.category <> 'Savings'
GROUP BY t.category, c.spending_class
ORDER BY total_spent DESC;

-- @query: 03. Top 5 Spending Categories | profile-scoped | Ranks the highest expense categories using aggregate SUM() and LIMIT.
SELECT
    category,
    ROUND(SUM(amount), 2) AS total_spent,
    COUNT(*) AS transaction_count
FROM transactions
WHERE profile_id = :profile_id
  AND transaction_type = 'Expense'
  AND category <> 'Savings'
GROUP BY category
ORDER BY total_spent DESC
LIMIT 5;

-- @query: 04. Monthly Income vs. Expense Summary | profile-scoped | Uses conditional aggregation (CASE WHEN) to pivot Income, Consumption Expenses, and Allocated Savings into monthly columns.
SELECT
    strftime('%Y-%m', date) AS month,
    ROUND(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END), 2) AS total_income,
    ROUND(SUM(CASE WHEN transaction_type = 'Expense' AND category <> 'Savings' THEN amount ELSE 0 END), 2) AS total_expenses,
    ROUND(SUM(CASE WHEN category = 'Savings' THEN amount ELSE 0 END), 2) AS allocated_savings
FROM transactions
WHERE profile_id = :profile_id
GROUP BY strftime('%Y-%m', date)
ORDER BY month ASC;

-- @query: 05. Monthly Net Savings & Savings Rate % | profile-scoped | Uses a Common Table Expression (CTE) to compute monthly net savings and savings rate percentage safely.
WITH monthly_cashflow AS (
    SELECT
        strftime('%Y-%m', date) AS month,
        SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END) AS income,
        SUM(CASE WHEN transaction_type = 'Expense' AND category <> 'Savings' THEN amount ELSE 0 END) AS expenses
    FROM transactions
    WHERE profile_id = :profile_id
    GROUP BY strftime('%Y-%m', date)
)
SELECT
    month,
    ROUND(income, 2) AS total_income,
    ROUND(expenses, 2) AS total_expenses,
    ROUND(income - expenses, 2) AS net_savings,
    CASE
        WHEN income > 0 THEN ROUND(100.0 * (income - expenses) / income, 2)
        ELSE 0.0
    END AS savings_rate_pct
FROM monthly_cashflow
ORDER BY month ASC;

-- @query: 06. Highest Single Expense Transaction | profile-scoped | Uses a correlated-free scalar subquery to fetch full details of the maximum consumption expense.
SELECT
    transaction_id,
    date,
    description,
    category,
    amount,
    payment_method,
    notes
FROM transactions
WHERE profile_id = :profile_id
  AND transaction_type = 'Expense'
  AND category <> 'Savings'
  AND amount = (
      SELECT MAX(amount)
      FROM transactions
      WHERE profile_id = :profile_id
        AND transaction_type = 'Expense'
        AND category <> 'Savings'
  );

-- @query: 07. Budget vs. Actual Expenditure & Status Flags | profile-scoped | LEFT JOINs budgets with aggregated actuals via a CTE and flags Healthy / Warning (>=80%) / Exceeded (>100%) with CASE WHEN.
WITH actuals AS (
    SELECT
        strftime('%Y-%m', date) AS month,
        category,
        SUM(amount) AS actual_spent
    FROM transactions
    WHERE profile_id = :profile_id
      AND transaction_type = 'Expense'
      AND category <> 'Savings'
    GROUP BY strftime('%Y-%m', date), category
)
SELECT
    b.month,
    b.category,
    ROUND(b.monthly_budget, 2) AS planned_budget,
    ROUND(COALESCE(a.actual_spent, 0), 2) AS actual_spent,
    ROUND(b.monthly_budget - COALESCE(a.actual_spent, 0), 2) AS remaining_budget,
    ROUND(100.0 * COALESCE(a.actual_spent, 0) / b.monthly_budget, 2) AS utilization_pct,
    CASE
        WHEN COALESCE(a.actual_spent, 0) > b.monthly_budget THEN 'Exceeded'
        WHEN COALESCE(a.actual_spent, 0) >= 0.8 * b.monthly_budget THEN 'Warning (>=80%)'
        ELSE 'Healthy'
    END AS budget_status
FROM budgets b
LEFT JOIN actuals a
    ON b.month = a.month AND b.category = a.category
WHERE b.profile_id = :profile_id
ORDER BY b.month DESC, utilization_pct DESC;

-- @query: 08. Month-over-Month (MoM) Expense Growth % | profile-scoped | Uses the LAG() window function inside a CTE to compare each month's expenses with the prior month.
WITH monthly_exp AS (
    SELECT
        strftime('%Y-%m', date) AS month,
        SUM(amount) AS total_expenses
    FROM transactions
    WHERE profile_id = :profile_id
      AND transaction_type = 'Expense'
      AND category <> 'Savings'
    GROUP BY strftime('%Y-%m', date)
)
SELECT
    month,
    ROUND(total_expenses, 2) AS current_month_expenses,
    ROUND(LAG(total_expenses) OVER (ORDER BY month), 2) AS previous_month_expenses,
    CASE
        WHEN LAG(total_expenses) OVER (ORDER BY month) > 0 THEN
            ROUND(
                100.0 * (total_expenses - LAG(total_expenses) OVER (ORDER BY month))
                / LAG(total_expenses) OVER (ORDER BY month),
                2
            )
        ELSE NULL
    END AS mom_growth_pct
FROM monthly_exp
ORDER BY month ASC;

-- @query: 09. Running Cumulative Net Savings | profile-scoped | Demonstrates a cumulative window frame SUM() OVER (ORDER BY month) to track wealth accumulation across months.
WITH monthly_net AS (
    SELECT
        strftime('%Y-%m', date) AS month,
        SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END) -
        SUM(CASE WHEN transaction_type = 'Expense' AND category <> 'Savings' THEN amount ELSE 0 END) AS net_savings
    FROM transactions
    WHERE profile_id = :profile_id
    GROUP BY strftime('%Y-%m', date)
)
SELECT
    month,
    ROUND(net_savings, 2) AS monthly_net_savings,
    ROUND(SUM(net_savings) OVER (ORDER BY month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2) AS cumulative_net_savings
FROM monthly_net
ORDER BY month ASC;

-- @query: 10. Recurring Expense Identification | profile-scoped | Identifies consistent charges appearing across at least 3 distinct months with HAVING.
SELECT
    description,
    category,
    COUNT(DISTINCT strftime('%Y-%m', date)) AS distinct_months,
    COUNT(*) AS total_occurrences,
    ROUND(AVG(amount), 2) AS avg_amount,
    ROUND(MIN(amount), 2) AS min_amount,
    ROUND(MAX(amount), 2) AS max_amount,
    ROUND(SUM(amount), 2) AS total_spent
FROM transactions
WHERE profile_id = :profile_id
  AND transaction_type = 'Expense'
GROUP BY lower(trim(description)), category
HAVING COUNT(DISTINCT strftime('%Y-%m', date)) >= 3
ORDER BY distinct_months DESC, total_spent DESC;

-- @query: 11. Above-Average Expense Transactions (Subquery) | profile-scoped | Uses a scalar subquery to find every consumption expense exceeding the profile's overall mean expense.
SELECT
    date,
    description,
    category,
    ROUND(amount, 2) AS amount,
    payment_method
FROM transactions
WHERE profile_id = :profile_id
  AND transaction_type = 'Expense'
  AND category <> 'Savings'
  AND amount > (
      SELECT AVG(amount)
      FROM transactions
      WHERE profile_id = :profile_id
        AND transaction_type = 'Expense'
        AND category <> 'Savings'
  )
ORDER BY amount DESC
LIMIT 25;

-- @query: 12. Essential vs. Discretionary Spending Breakdown | profile-scoped | Joins transactions with categories to quantify Essential vs. Discretionary consumption ratios.
SELECT
    COALESCE(c.spending_class, 'Discretionary') AS spending_class,
    COUNT(*) AS txn_count,
    ROUND(SUM(t.amount), 2) AS total_spent,
    ROUND(AVG(t.amount), 2) AS avg_ticket,
    ROUND(100.0 * SUM(t.amount) / SUM(SUM(t.amount)) OVER (), 2) AS share_pct
FROM transactions t
LEFT JOIN categories c ON t.category_id = c.category_id
WHERE t.profile_id = :profile_id
  AND t.transaction_type = 'Expense'
  AND t.category <> 'Savings'
GROUP BY c.spending_class
ORDER BY total_spent DESC;

-- @query: 13. Weekday vs. Weekend Spending Behaviour | profile-scoped | Uses SQLite strftime('%w') to compare weekday (Mon-Fri) versus weekend (Sat-Sun) spending.
SELECT
    CASE
        WHEN strftime('%w', date) IN ('0', '6') THEN 'Weekend'
        ELSE 'Weekday'
    END AS day_type,
    COUNT(*) AS txn_count,
    ROUND(SUM(amount), 2) AS total_spent,
    ROUND(AVG(amount), 2) AS avg_ticket
FROM transactions
WHERE profile_id = :profile_id
  AND transaction_type = 'Expense'
  AND category <> 'Savings'
GROUP BY day_type
ORDER BY avg_ticket DESC;

-- @query: 14. Payment Method Distribution | profile-scoped | Ranks spending volume and transaction frequency by payment method.
SELECT
    payment_method,
    COUNT(*) AS txn_count,
    ROUND(SUM(amount), 2) AS total_spent,
    ROUND(AVG(amount), 2) AS avg_amount,
    ROUND(100.0 * SUM(amount) / SUM(SUM(amount)) OVER (), 2) AS share_pct
FROM transactions
WHERE profile_id = :profile_id
  AND transaction_type = 'Expense'
  AND category <> 'Savings'
GROUP BY payment_method
ORDER BY total_spent DESC;

-- @query: 15. Top Transaction per Category (Window RANK) | profile-scoped | Uses RANK() OVER (PARTITION BY category ORDER BY amount DESC) to surface the single largest expense in every category.
WITH ranked_txns AS (
    SELECT
        category,
        date,
        description,
        amount,
        RANK() OVER (PARTITION BY category ORDER BY amount DESC) AS rnk
    FROM transactions
    WHERE profile_id = :profile_id
      AND transaction_type = 'Expense'
      AND category <> 'Savings'
)
SELECT
    category,
    date,
    description,
    ROUND(amount, 2) AS highest_amount
FROM ranked_txns
WHERE rnk = 1
ORDER BY highest_amount DESC;

-- @query: 16. Synthetic Sample vs. User-Entered Data Audit | profile-scoped | Distinguishes synthetic demo records from real user-entered/imported transactions using data_source flags.
SELECT
    CASE WHEN is_sample = 1 THEN 'Synthetic Sample' ELSE 'User-Entered / Imported' END AS origin,
    data_source,
    COUNT(*) AS record_count,
    ROUND(SUM(amount), 2) AS total_volume,
    MIN(date) AS earliest_date,
    MAX(date) AS latest_date
FROM transactions
WHERE profile_id = :profile_id
GROUP BY is_sample, data_source
ORDER BY origin DESC, record_count DESC;

-- @query: 17. Student vs. Working Professional Comparison | cross-profile | Side-by-side comparison across independent profiles using JOINs and conditional aggregates (never mixes totals together).
SELECT
    p.profile_name,
    p.financial_stage,
    COUNT(t.transaction_id) AS total_transactions,
    ROUND(SUM(CASE WHEN t.transaction_type = 'Income' THEN t.amount ELSE 0 END), 2) AS total_income,
    ROUND(SUM(CASE WHEN t.transaction_type = 'Expense' AND t.category <> 'Savings' THEN t.amount ELSE 0 END), 2) AS total_expenses,
    ROUND(SUM(CASE WHEN t.category = 'Savings' THEN t.amount ELSE 0 END), 2) AS allocated_savings,
    ROUND(
        SUM(CASE WHEN t.transaction_type = 'Income' THEN t.amount ELSE 0 END) -
        SUM(CASE WHEN t.transaction_type = 'Expense' AND t.category <> 'Savings' THEN t.amount ELSE 0 END),
        2
    ) AS net_savings,
    CASE
        WHEN SUM(CASE WHEN t.transaction_type = 'Income' THEN t.amount ELSE 0 END) > 0 THEN
            ROUND(
                100.0 * (
                    SUM(CASE WHEN t.transaction_type = 'Income' THEN t.amount ELSE 0 END) -
                    SUM(CASE WHEN t.transaction_type = 'Expense' AND t.category <> 'Savings' THEN t.amount ELSE 0 END)
                ) / SUM(CASE WHEN t.transaction_type = 'Income' THEN t.amount ELSE 0 END),
                2
            )
        ELSE 0.0
    END AS savings_rate_pct
FROM profiles p
LEFT JOIN transactions t ON p.profile_id = t.profile_id
GROUP BY p.profile_id, p.profile_name, p.financial_stage
ORDER BY p.profile_id ASC;
