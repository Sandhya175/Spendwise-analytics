"""
Budget Management & Variance Analysis Module for SpendWise Analytics.

Compares monthly category-level planned budgets against actual consumption
expenditure and flags:
  - Healthy  : utilization < 80%
  - Warning  : 80% <= utilization <= 100%
  - Exceeded : utilization > 100%
"""

from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd

import config
from src.preprocessing import split_income_expense


def evaluate_budget_performance(
    transactions_df: pd.DataFrame,
    budgets_df: pd.DataFrame,
    month: Optional[str] = None,
) -> pd.DataFrame:
    """
    Join planned monthly budgets with actual category expenditure for one month
    (or all months if `month=None`).

    Calculated columns:
      - `planned_budget`: budgeted amount for category + month
      - `actual_spent`: total consumption expense in that category + month
      - `remaining_budget`: planned_budget - actual_spent (can be negative if exceeded)
      - `utilization_pct`: (actual_spent / planned_budget) * 100
      - `overspend_amount`: max(actual_spent - planned_budget, 0)
      - `status`: 'Healthy' | 'Warning' | 'Exceeded'
    """
    cols = [
        "month",
        "category",
        "planned_budget",
        "actual_spent",
        "remaining_budget",
        "utilization_pct",
        "overspend_amount",
        "status",
    ]
    if budgets_df is None or budgets_df.empty:
        return pd.DataFrame(columns=cols)

    b_df = budgets_df.copy()
    if month:
        b_df = b_df[b_df["month"] == month].copy()
    if b_df.empty:
        return pd.DataFrame(columns=cols)

    # Actual expenses exclude 'Savings' transfer entries
    _inc, exp_df, _sav = split_income_expense(transactions_df)
    if not exp_df.empty:
        if month:
            exp_df = exp_df[exp_df["month"] == month].copy()
        actuals = (
            exp_df.groupby(["month", "category"], as_index=False)["amount"]
            .sum()
            .rename(columns={"amount": "actual_spent"})
        )
    else:
        actuals = pd.DataFrame(columns=["month", "category", "actual_spent"])

    merged = b_df[["month", "category", "monthly_budget"]].merge(
        actuals,
        on=["month", "category"],
        how="left",
    )
    merged["actual_spent"] = merged["actual_spent"].fillna(0.0).round(2)
    merged = merged.rename(columns={"monthly_budget": "planned_budget"})
    merged["planned_budget"] = merged["planned_budget"].astype(float).round(2)

    merged["remaining_budget"] = (merged["planned_budget"] - merged["actual_spent"]).round(2)
    merged["utilization_pct"] = np.where(
        merged["planned_budget"] > 0,
        (merged["actual_spent"] / merged["planned_budget"]) * 100.0,
        0.0,
    ).round(2)
    merged["overspend_amount"] = np.maximum(merged["actual_spent"] - merged["planned_budget"], 0.0).round(2)

    def _status_label(pct: float) -> str:
        if pct > config.BUDGET_EXCEEDED_THRESHOLD * 100:
            return "Exceeded"
        if pct >= config.BUDGET_WARNING_THRESHOLD * 100:
            return "Warning"
        return "Healthy"

    merged["status"] = merged["utilization_pct"].apply(_status_label)
    merged = merged.sort_values(["month", "utilization_pct"], ascending=[False, False]).reset_index(drop=True)
    return merged[cols]


def summarize_budget_totals(performance_df: pd.DataFrame) -> dict[str, float | int]:
    """Compute aggregate KPIs from a budget performance DataFrame."""
    if performance_df is None or performance_df.empty:
        return {
            "total_planned": 0.0,
            "total_actual": 0.0,
            "total_remaining": 0.0,
            "overall_utilization_pct": 0.0,
            "total_overspend": 0.0,
            "exceeded_count": 0,
            "warning_count": 0,
            "healthy_count": 0,
        }

    total_planned = float(performance_df["planned_budget"].sum())
    total_actual = float(performance_df["actual_spent"].sum())
    total_remaining = total_planned - total_actual
    overall_util = (total_actual / total_planned * 100.0) if total_planned > 0 else 0.0

    return {
        "total_planned": round(total_planned, 2),
        "total_actual": round(total_actual, 2),
        "total_remaining": round(total_remaining, 2),
        "overall_utilization_pct": round(overall_util, 2),
        "total_overspend": round(float(performance_df["overspend_amount"].sum()), 2),
        "exceeded_count": int((performance_df["status"] == "Exceeded").sum()),
        "warning_count": int((performance_df["status"] == "Warning").sum()),
        "healthy_count": int((performance_df["status"] == "Healthy").sum()),
    }


def find_unbudgeted_expenses(
    transactions_df: pd.DataFrame,
    budgets_df: pd.DataFrame,
    month: str,
) -> pd.DataFrame:
    """Identify expense categories with spending in `month` but no planned budget."""
    _inc, exp_df, _sav = split_income_expense(transactions_df)
    if exp_df.empty:
        return pd.DataFrame(columns=["category", "actual_spent", "transaction_count"])

    exp_m = exp_df[exp_df["month"] == month]
    if exp_m.empty:
        return pd.DataFrame(columns=["category", "actual_spent", "transaction_count"])

    budgeted_cats = set()
    if budgets_df is not None and not budgets_df.empty:
        budgeted_cats = set(budgets_df.loc[budgets_df["month"] == month, "category"].tolist())

    unbudgeted = exp_m[~exp_m["category"].isin(budgeted_cats)]
    if unbudgeted.empty:
        return pd.DataFrame(columns=["category", "actual_spent", "transaction_count"])

    return (
        unbudgeted.groupby("category", as_index=False)["amount"]
        .agg(actual_spent="sum", transaction_count="count")
        .sort_values("actual_spent", ascending=False)
        .reset_index(drop=True)
        .round(2)
    )
