"""
Deterministic Rule-Based Financial Insights Engine.

Generates plain-English observations directly from filtered transaction data,
budget comparisons, recurring-expense detections, and statistical IQR outliers.

IMPORTANT: This module uses 100% transparent, auditable Python rules—NO LLM or
fabricated AI commentary.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

import config
from src import analysis, anomaly_detection, budget


def _fmt(amount: float) -> str:
    """Format numeric currency cleanly using the configured symbol."""
    return f"{config.CURRENCY_SYMBOL}{amount:,.2f}"


def generate_insights(
    transactions_df: pd.DataFrame,
    budgets_df: pd.DataFrame | None = None,
    profile_name: str = "Selected Profile",
) -> list[dict[str, str]]:
    """
    Produce a structured list of insights with keys:
      - `title`: short headline
      - `message`: clear explanation grounded in exact computed numbers
      - `severity`: 'positive' | 'info' | 'warning' | 'alert'
      - `category`: topic badge ('Savings' | 'Spending' | 'Budget' | 'Behaviour' | 'Statistics')
    """
    insights: list[dict[str, str]] = []

    if transactions_df is None or transactions_df.empty:
        return [
            {
                "title": "No Transactions Available",
                "message": f"Add or import transactions for {profile_name} to unlock data-driven insights.",
                "severity": "info",
                "category": "Data",
            }
        ]

    kpis = analysis.calculate_kpis(transactions_df)
    m_sum = analysis.monthly_summary(transactions_df)
    cat_sum = analysis.category_summary(transactions_df)
    ed_sum = analysis.essential_vs_discretionary_summary(transactions_df)
    wk_sum = analysis.weekday_vs_weekend_summary(transactions_df)

    # 1. Savings Rate Health
    sr = kpis["savings_rate"]
    if kpis["total_income"] > 0:
        if sr >= 25:
            insights.append({
                "title": "Strong Savings Rate",
                "message": (
                    f"{profile_name} saved {sr:.1f}% of total income "
                    f"({_fmt(kpis['net_savings'])} net savings out of {_fmt(kpis['total_income'])} earned)."
                ),
                "severity": "positive",
                "category": "Savings",
            })
        elif sr >= 10:
            insights.append({
                "title": "Moderate Savings Rate",
                "message": (
                    f"Net savings stand at {sr:.1f}% ({_fmt(kpis['net_savings'])}). "
                    "Reviewing discretionary categories can help raise this buffer above 20%."
                ),
                "severity": "info",
                "category": "Savings",
            })
        elif sr >= 0:
            insights.append({
                "title": "Low Savings Margin",
                "message": (
                    f"Only {sr:.1f}% ({_fmt(kpis['net_savings'])}) of income remained after consumption expenses. "
                    "Consider tightening flexible budgets."
                ),
                "severity": "warning",
                "category": "Savings",
            })
        else:
            insights.append({
                "title": "Expense Deficit Detected",
                "message": (
                    f"Consumption expenses ({_fmt(kpis['total_expenses'])}) exceeded income "
                    f"({_fmt(kpis['total_income'])}) by {_fmt(abs(kpis['net_savings']))}."
                ),
                "severity": "alert",
                "category": "Savings",
            })

    # 2. Highest Spending Category
    if not cat_sum.empty:
        top = cat_sum.iloc[0]
        insights.append({
            "title": f"Highest Spending Category: {top['category']}",
            "message": (
                f"{top['category']} accounted for {_fmt(top['total_amount'])} "
                f"({top['share_pct']:.1f}% of total consumption expenses across {int(top['transaction_count'])} transactions)."
            ),
            "severity": "info",
            "category": "Spending",
        })

    # 3. Month-over-Month Expense & Savings Comparison (latest two months)
    if len(m_sum) >= 2:
        latest = m_sum.iloc[-1]
        prev = m_sum.iloc[-2]
        exp_diff = latest["total_expenses"] - prev["total_expenses"]
        if prev["total_expenses"] > 0:
            pct = (exp_diff / prev["total_expenses"]) * 100.0
            if pct > 5:
                insights.append({
                    "title": f"Monthly Expenses Rose in {latest['month_name']}",
                    "message": (
                        f"Total expenses increased by {pct:.1f}% ({_fmt(exp_diff)}) compared with "
                        f"{prev['month_name']} ({_fmt(prev['total_expenses'])} → {_fmt(latest['total_expenses'])})."
                    ),
                    "severity": "warning",
                    "category": "Spending",
                })
            elif pct < -5:
                insights.append({
                    "title": f"Monthly Expenses Dropped in {latest['month_name']}",
                    "message": (
                        f"Total expenses decreased by {abs(pct):.1f}% ({_fmt(abs(exp_diff))}) compared with "
                        f"{prev['month_name']} ({_fmt(prev['total_expenses'])} → {_fmt(latest['total_expenses'])})."
                    ),
                    "severity": "positive",
                    "category": "Spending",
                })

        sr_delta = latest["savings_rate"] - prev["savings_rate"]
        if abs(sr_delta) >= 2.0:
            direction = "improved" if sr_delta > 0 else "declined"
            insights.append({
                "title": f"Savings Rate {direction.title()} in {latest['month_name']}",
                "message": (
                    f"Savings rate {direction} by {abs(sr_delta):.1f} percentage points "
                    f"({prev['savings_rate']:.1f}% in {prev['month_name']} → {latest['savings_rate']:.1f}% in {latest['month_name']})."
                ),
                "severity": "positive" if sr_delta > 0 else "warning",
                "category": "Savings",
            })

        # Category-level MoM spikes between latest two months
        cat_months = transactions_df.copy()
        cat_months["month"] = pd.to_datetime(cat_months["date"]).dt.strftime("%Y-%m")
        cat_exp = cat_months[
            (cat_months["transaction_type"] == "Expense")
            & (cat_months["category"].str.lower() != config.SAVINGS_CATEGORY_NAME.lower())
        ]
        if not cat_exp.empty:
            c_prev = cat_exp[cat_exp["month"] == prev["month"]].groupby("category")["amount"].sum()
            c_curr = cat_exp[cat_exp["month"] == latest["month"]].groupby("category")["amount"].sum()
            deltas = (c_curr - c_prev).dropna().sort_values(ascending=False)
            if not deltas.empty and deltas.iloc[0] > 300:
                inc_cat = deltas.index[0]
                insights.append({
                    "title": f"{inc_cat} Spending Increased",
                    "message": (
                        f"Your {inc_cat} expenditure increased by {_fmt(float(deltas.iloc[0]))} in "
                        f"{latest['month_name']} compared with {prev['month_name']} "
                        f"({_fmt(float(c_prev[inc_cat]))} → {_fmt(float(c_curr[inc_cat]))})."
                    ),
                    "severity": "warning",
                    "category": "Spending",
                })

    # 4. Essential vs Discretionary Balance
    if not ed_sum.empty:
        disc_row = ed_sum[ed_sum["spending_class"] == "Discretionary"]
        if not disc_row.empty:
            disc_pct = float(disc_row.iloc[0]["share_pct"])
            disc_amt = float(disc_row.iloc[0]["total_amount"])
            severity = "warning" if disc_pct > 35 else "info"
            insights.append({
                "title": "Discretionary Share of Spending",
                "message": (
                    f"Discretionary categories (shopping, entertainment, subscriptions) represent "
                    f"{disc_pct:.1f}% ({_fmt(disc_amt)}) of total consumption expenses."
                ),
                "severity": severity,
                "category": "Behaviour",
            })

    # 5. Weekday vs Weekend Spending Pattern
    if len(wk_sum) == 2:
        wk_end = wk_sum[wk_sum["day_type"] == "Weekend"].iloc[0]
        wk_day = wk_sum[wk_sum["day_type"] == "Weekday"].iloc[0]
        if wk_end["avg_amount"] > wk_day["avg_amount"] * 1.15:
            ratio = wk_end["avg_amount"] / wk_day["avg_amount"]
            insights.append({
                "title": "Higher Average Weekend Ticket Size",
                "message": (
                    f"Weekend transactions average {_fmt(wk_end['avg_amount'])}, which is "
                    f"{ratio:.2f}× higher than weekday transactions ({_fmt(wk_day['avg_amount'])})."
                ),
                "severity": "info",
                "category": "Behaviour",
            })

    # 6. Budget Alerts for Latest Active Month
    if budgets_df is not None and not budgets_df.empty and not m_sum.empty:
        latest_month = str(m_sum.iloc[-1]["month"])
        perf = budget.evaluate_budget_performance(transactions_df, budgets_df, month=latest_month)
        if not perf.empty:
            exceeded = perf[perf["status"] == "Exceeded"]
            warnings = perf[perf["status"] == "Warning"]
            for _, row in exceeded.head(3).iterrows():
                insights.append({
                    "title": f"Budget Exceeded: {row['category']} ({latest_month})",
                    "message": (
                        f"{row['category']} reached {row['utilization_pct']:.1f}% of its monthly budget "
                        f"({_fmt(row['actual_spent'])} spent vs {_fmt(row['planned_budget'])} planned — "
                        f"overspent by {_fmt(row['overspend_amount'])})."
                    ),
                    "severity": "alert",
                    "category": "Budget",
                })
            for _, row in warnings.head(2).iterrows():
                insights.append({
                    "title": f"Approaching Budget Limit: {row['category']} ({latest_month})",
                    "message": (
                        f"{row['category']} is at {row['utilization_pct']:.1f}% of its {latest_month} budget "
                        f"({_fmt(row['remaining_budget'])} remaining)."
                    ),
                    "severity": "warning",
                    "category": "Budget",
                })

    # 7. Recurring Expenses Overview
    recurring = anomaly_detection.detect_recurring_expenses(transactions_df)
    if not recurring.empty:
        est_monthly = float(recurring["avg_amount"].sum())
        insights.append({
            "title": f"{len(recurring)} Recurring Expenses Identified",
            "message": (
                f"Detected {len(recurring)} consistent multi-month commitments totaling roughly "
                f"{_fmt(est_monthly)} per cycle (e.g., {', '.join(recurring['description'].head(3).tolist())})."
            ),
            "severity": "info",
            "category": "Behaviour",
        })

    # 8. Statistical IQR High-Expense Outliers
    outliers, stats = anomaly_detection.detect_high_expense_outliers_iqr(transactions_df, mode="global")
    if not outliers.empty:
        top_out = outliers.iloc[0]
        insights.append({
            "title": f"{len(outliers)} Statistically High Expense(s) (IQR Method)",
            "message": (
                f"Using Tukey's fence (Q3 + 1.5×IQR = {_fmt(stats['upper_fence'])}), "
                f"{len(outliers)} transaction(s) exceeded normal spending range. "
                f"Largest: {top_out['description']} ({_fmt(top_out['amount'])} on {top_out['date']})."
            ),
            "severity": "warning",
            "category": "Statistics",
        })

    return insights
