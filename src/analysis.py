"""
Core Financial Analytics Module (Pandas & NumPy) for SpendWise Analytics.

Every function includes comments explaining the analytical calculation so a
fresher Data Analyst can clearly explain the logic in interviews.

Key Accounting Convention:
  - Transactions with category == 'Savings' (e.g., mutual fund SIP transfers)
    are stored with transaction_type = 'Expense' to preserve the strict
    Income/Expense schema, but are EXCLUDED from consumption expenditure so
    allocated savings are never double-counted as money spent.
  - `net_savings` = total_income - total_expenses (consumption only)
  - `allocated_savings` = sum of 'Savings' transfer transactions
  - `savings_rate` = (net_savings / total_income) * 100
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.preprocessing import DAY_ORDER, enrich_transactions, split_income_expense


def calculate_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Compute top-level financial KPIs from a profile-scoped DataFrame."""
    income_df, expense_df, savings_df = split_income_expense(df)

    total_income = float(income_df["amount"].sum()) if not income_df.empty else 0.0
    total_expenses = float(expense_df["amount"].sum()) if not expense_df.empty else 0.0
    allocated_savings = float(savings_df["amount"].sum()) if not savings_df.empty else 0.0

    # Net savings = cash earned minus consumption expenses (before SIP/FD allocation)
    net_savings = total_income - total_expenses
    unallocated_cash = net_savings - allocated_savings
    savings_rate = (net_savings / total_income * 100.0) if total_income > 0 else 0.0
    expense_ratio = (total_expenses / total_income * 100.0) if total_income > 0 else 0.0

    all_non_transfer = pd.concat([income_df, expense_df], ignore_index=True)
    avg_transaction = float(all_non_transfer["amount"].mean()) if not all_non_transfer.empty else 0.0
    avg_expense = float(expense_df["amount"].mean()) if not expense_df.empty else 0.0
    median_expense = float(expense_df["amount"].median()) if not expense_df.empty else 0.0

    top_category = "N/A"
    top_category_amount = 0.0
    if not expense_df.empty:
        cat_totals = expense_df.groupby("category")["amount"].sum().sort_values(ascending=False)
        top_category = str(cat_totals.index[0])
        top_category_amount = float(cat_totals.iloc[0])

    return {
        "total_income": round(total_income, 2),
        "total_expenses": round(total_expenses, 2),
        "allocated_savings": round(allocated_savings, 2),
        "net_savings": round(net_savings, 2),
        "unallocated_cash": round(unallocated_cash, 2),
        "savings_rate": round(savings_rate, 2),
        "expense_ratio": round(expense_ratio, 2),
        "avg_transaction": round(avg_transaction, 2),
        "avg_expense": round(avg_expense, 2),
        "median_expense": round(median_expense, 2),
        "transaction_count": int(len(df)) if df is not None else 0,
        "income_count": int(len(income_df)),
        "expense_count": int(len(expense_df)),
        "top_category": top_category,
        "top_category_amount": round(top_category_amount, 2),
    }


def monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Build a monthly aggregation table with income, consumption expenses,
    allocated savings transfers, net savings, savings rate, and MoM expense growth.
    """
    enriched = enrich_transactions(df)
    cols = [
        "month",
        "month_name",
        "total_income",
        "total_expenses",
        "allocated_savings",
        "net_savings",
        "savings_rate",
        "expense_count",
        "avg_expense",
        "mom_expense_growth_pct",
    ]
    if enriched.empty:
        return pd.DataFrame(columns=cols)

    income_m = (
        enriched[enriched["transaction_type"] == "Income"]
        .groupby("month")["amount"]
        .sum()
        .rename("total_income")
    )
    expense_rows = enriched[(enriched["transaction_type"] == "Expense") & (~enriched["is_savings_transfer"])]
    expense_m = expense_rows.groupby("month")["amount"].agg(
        total_expenses="sum",
        expense_count="count",
        avg_expense="mean",
    )
    alloc_m = (
        enriched[enriched["is_savings_transfer"]]
        .groupby("month")["amount"]
        .sum()
        .rename("allocated_savings")
    )

    all_months = pd.Index(sorted(enriched["month"].dropna().unique()), name="month")
    summary = pd.DataFrame(index=all_months).join([income_m, expense_m, alloc_m]).fillna(0.0).reset_index()

    summary["month_name"] = pd.to_datetime(summary["month"] + "-01").dt.strftime("%b %Y")
    summary["net_savings"] = (summary["total_income"] - summary["total_expenses"]).round(2)

    # Vectorized safe division using NumPy to avoid ZeroDivisionError / inf
    summary["savings_rate"] = np.where(
        summary["total_income"] > 0,
        (summary["net_savings"] / summary["total_income"]) * 100.0,
        0.0,
    ).round(2)

    # Month-over-Month (MoM) expense growth: ((Current - Prev) / Prev) * 100
    prev_exp = summary["total_expenses"].shift(1)
    summary["mom_expense_growth_pct"] = np.where(
        prev_exp > 0,
        ((summary["total_expenses"] - prev_exp) / prev_exp) * 100.0,
        np.nan,
    ).round(2)

    summary["total_income"] = summary["total_income"].round(2)
    summary["total_expenses"] = summary["total_expenses"].round(2)
    summary["allocated_savings"] = summary["allocated_savings"].round(2)
    summary["avg_expense"] = summary["avg_expense"].round(2)
    summary["expense_count"] = summary["expense_count"].astype(int)

    return summary[cols]


def yearly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate income, expenses, allocated savings, and savings rate by year."""
    enriched = enrich_transactions(df)
    if enriched.empty:
        return pd.DataFrame(
            columns=["year", "total_income", "total_expenses", "allocated_savings", "net_savings", "savings_rate"]
        )

    monthly = monthly_summary(enriched)
    monthly["year"] = monthly["month"].str.slice(0, 4).astype(int)
    grouped = (
        monthly.groupby("year", as_index=False)[
            ["total_income", "total_expenses", "allocated_savings", "net_savings"]
        ]
        .sum()
    )
    grouped["savings_rate"] = np.where(
        grouped["total_income"] > 0,
        (grouped["net_savings"] / grouped["total_income"]) * 100.0,
        0.0,
    ).round(2)
    return grouped.round(2)


def category_summary(df: pd.DataFrame, include_savings_transfers: bool = False) -> pd.DataFrame:
    """
    Summarize consumption expenses by category:
    total spent, transaction count, mean, median, max, and share of total spend (%).
    """
    enriched = enrich_transactions(df)
    cols = [
        "category",
        "spending_class",
        "total_amount",
        "transaction_count",
        "avg_amount",
        "median_amount",
        "max_amount",
        "share_pct",
    ]
    if enriched.empty:
        return pd.DataFrame(columns=cols)

    exp = enriched[enriched["transaction_type"] == "Expense"].copy()
    if not include_savings_transfers:
        exp = exp[~exp["is_savings_transfer"]]

    if exp.empty:
        return pd.DataFrame(columns=cols)

    grouped = (
        exp.groupby(["category", "spending_class"], as_index=False)["amount"]
        .agg(
            total_amount="sum",
            transaction_count="count",
            avg_amount="mean",
            median_amount="median",
            max_amount="max",
        )
        .sort_values("total_amount", ascending=False)
        .reset_index(drop=True)
    )
    total_spend = float(grouped["total_amount"].sum())
    grouped["share_pct"] = (
        (grouped["total_amount"] / total_spend * 100.0) if total_spend > 0 else 0.0
    ).round(2)

    for col in ("total_amount", "avg_amount", "median_amount", "max_amount"):
        grouped[col] = grouped[col].round(2)

    return grouped[cols]


def category_monthly_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Pivot table of monthly consumption expenses by category (for heatmaps)."""
    _inc, exp, _sav = split_income_expense(df)
    if exp.empty:
        return pd.DataFrame()
    pivot = exp.pivot_table(
        index="category",
        columns="month",
        values="amount",
        aggfunc="sum",
        fill_value=0.0,
    )
    return pivot.loc[pivot.sum(axis=1).sort_values(ascending=False).index].round(2)


def day_of_week_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Analyze consumption spending across days of the week (Monday → Sunday)."""
    _inc, exp, _sav = split_income_expense(df)
    cols = ["day_name", "day_type", "total_amount", "transaction_count", "avg_amount"]
    if exp.empty:
        return pd.DataFrame(columns=cols)

    grouped = (
        exp.groupby(["day_name", "day_type"], as_index=False)["amount"]
        .agg(total_amount="sum", transaction_count="count", avg_amount="mean")
    )
    grouped["day_name"] = pd.Categorical(grouped["day_name"], categories=DAY_ORDER, ordered=True)
    grouped = grouped.sort_values("day_name").reset_index(drop=True)
    grouped["total_amount"] = grouped["total_amount"].round(2)
    grouped["avg_amount"] = grouped["avg_amount"].round(2)
    return grouped[cols]


def weekday_vs_weekend_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Compare total, average, and share of consumption spending on weekdays vs weekends."""
    _inc, exp, _sav = split_income_expense(df)
    cols = ["day_type", "total_amount", "transaction_count", "avg_amount", "share_pct"]
    if exp.empty:
        return pd.DataFrame(columns=cols)

    grouped = (
        exp.groupby("day_type", as_index=False)["amount"]
        .agg(total_amount="sum", transaction_count="count", avg_amount="mean")
    )
    total = float(grouped["total_amount"].sum())
    grouped["share_pct"] = ((grouped["total_amount"] / total * 100.0) if total > 0 else 0.0).round(2)
    grouped["total_amount"] = grouped["total_amount"].round(2)
    grouped["avg_amount"] = grouped["avg_amount"].round(2)
    return grouped[cols]


def payment_method_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Distribution of consumption expenses across payment methods."""
    _inc, exp, _sav = split_income_expense(df)
    cols = ["payment_method", "total_amount", "transaction_count", "avg_amount", "share_pct"]
    if exp.empty:
        return pd.DataFrame(columns=cols)

    grouped = (
        exp.groupby("payment_method", as_index=False)["amount"]
        .agg(total_amount="sum", transaction_count="count", avg_amount="mean")
        .sort_values("total_amount", ascending=False)
        .reset_index(drop=True)
    )
    total = float(grouped["total_amount"].sum())
    grouped["share_pct"] = ((grouped["total_amount"] / total * 100.0) if total > 0 else 0.0).round(2)
    grouped["total_amount"] = grouped["total_amount"].round(2)
    grouped["avg_amount"] = grouped["avg_amount"].round(2)
    return grouped[cols]


def essential_vs_discretionary_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Compare Essential versus Discretionary consumption expenditure."""
    _inc, exp, _sav = split_income_expense(df)
    cols = ["spending_class", "total_amount", "transaction_count", "avg_amount", "share_pct"]
    if exp.empty:
        return pd.DataFrame(columns=cols)

    grouped = (
        exp.groupby("spending_class", as_index=False)["amount"]
        .agg(total_amount="sum", transaction_count="count", avg_amount="mean")
        .sort_values("total_amount", ascending=False)
        .reset_index(drop=True)
    )
    total = float(grouped["total_amount"].sum())
    grouped["share_pct"] = ((grouped["total_amount"] / total * 100.0) if total > 0 else 0.0).round(2)
    grouped["total_amount"] = grouped["total_amount"].round(2)
    grouped["avg_amount"] = grouped["avg_amount"].round(2)
    return grouped[cols]


def savings_trend_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Compute cumulative net savings and rolling 3-month average savings rate."""
    m = monthly_summary(df)
    if m.empty:
        return pd.DataFrame(
            columns=["month", "month_name", "net_savings", "allocated_savings", "savings_rate", "cumulative_savings", "rolling_3m_savings_rate"]
        )
    out = m[["month", "month_name", "net_savings", "allocated_savings", "savings_rate"]].copy()
    out["cumulative_savings"] = out["net_savings"].cumsum().round(2)
    out["rolling_3m_savings_rate"] = out["savings_rate"].rolling(window=3, min_periods=1).mean().round(2)
    return out


def describe_expense_distribution(df: pd.DataFrame) -> dict[str, float]:
    """Return descriptive statistics (mean, median, std, min, Q1, Q3, IQR, max) for expenses."""
    _inc, exp, _sav = split_income_expense(df)
    if exp.empty:
        return {
            "count": 0,
            "mean": 0.0,
            "median": 0.0,
            "std": 0.0,
            "min": 0.0,
            "q1": 0.0,
            "q3": 0.0,
            "iqr": 0.0,
            "max": 0.0,
        }
    vals = exp["amount"].to_numpy(dtype=float)
    q1 = float(np.percentile(vals, 25))
    q3 = float(np.percentile(vals, 75))
    return {
        "count": int(len(vals)),
        "mean": round(float(np.mean(vals)), 2),
        "median": round(float(np.median(vals)), 2),
        "std": round(float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0, 2),
        "min": round(float(np.min(vals)), 2),
        "q1": round(q1, 2),
        "q3": round(q3, 2),
        "iqr": round(q3 - q1, 2),
        "max": round(float(np.max(vals)), 2),
    }
