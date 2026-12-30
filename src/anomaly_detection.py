"""
Spending Behaviour, Recurring Expense & Statistical Outlier Detection Module.

Implements transparent, mathematically documented methods ONLY:
  1. Recurring Expenses:
       Groups transactions by normalized description and category across distinct
       months. A charge is flagged as recurring if it appears in at least
       `min_months` distinct calendar months (default: 2) AND has low amount
       dispersion (CV <= 0.25, or identical amount).
  2. High-Expense Outliers (Tukey's IQR Fence Method):
       For a given distribution of consumption expenses (global OR within each
       category with >= 4 observations):
         Q1 = 25th percentile
         Q3 = 75th percentile
         IQR = Q3 - Q1
         Upper Fence = Q3 + k * IQR   (default k = 1.5)
       Transactions strictly above the Upper Fence are flagged as statistically
       unusually high expenses. Normal purchases are NOT labeled as anomalies.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import config
from src.preprocessing import split_income_expense


def detect_recurring_expenses(
    df: pd.DataFrame,
    min_months: int = config.RECURRING_MIN_OCCURRENCES,
    include_savings_transfers: bool = True,
) -> pd.DataFrame:
    """
    Identify likely recurring expenses (rent, subscriptions, mobile recharge,
    utilities, SIP transfers) appearing across multiple distinct months.
    """
    cols = [
        "description",
        "category",
        "months_observed",
        "total_occurrences",
        "avg_amount",
        "min_amount",
        "max_amount",
        "amount_cv",
        "total_annualized_actual",
        "last_date",
        "frequency_label",
    ]
    _inc, exp_df, sav_df = split_income_expense(df)
    pool = pd.concat([exp_df, sav_df], ignore_index=True) if include_savings_transfers else exp_df.copy()
    if pool.empty:
        return pd.DataFrame(columns=cols)

    pool["desc_norm"] = pool["description"].astype(str).str.strip().str.lower()

    grouped = (
        pool.groupby(["desc_norm", "category"], as_index=False)
        .agg(
            description=("description", "first"),
            months_observed=("month", "nunique"),
            total_occurrences=("transaction_id", "count") if "transaction_id" in pool.columns else ("amount", "count"),
            avg_amount=("amount", "mean"),
            std_amount=("amount", "std"),
            min_amount=("amount", "min"),
            max_amount=("amount", "max"),
            total_annualized_actual=("amount", "sum"),
            last_date=("date", "max"),
        )
    )
    grouped["std_amount"] = grouped["std_amount"].fillna(0.0)
    # Coefficient of Variation (CV = std / mean) measures payment consistency
    grouped["amount_cv"] = np.where(
        grouped["avg_amount"] > 0,
        grouped["std_amount"] / grouped["avg_amount"],
        0.0,
    ).round(3)

    # Keep only items appearing across >= min_months with consistent amounts (CV <= 0.30)
    recurring = grouped[
        (grouped["months_observed"] >= min_months) & (grouped["amount_cv"] <= 0.30)
    ].copy()

    if recurring.empty:
        return pd.DataFrame(columns=cols)

    def _freq_label(months_count: int) -> str:
        if months_count >= 10:
            return "Monthly (Regular)"
        if months_count >= 5:
            return "Bi-Monthly / Frequent"
        return "Periodic"

    recurring["frequency_label"] = recurring["months_observed"].apply(_freq_label)
    for col in ("avg_amount", "min_amount", "max_amount", "total_annualized_actual"):
        recurring[col] = recurring[col].round(2)

    recurring = recurring.sort_values(
        ["months_observed", "total_annualized_actual"],
        ascending=[False, False],
    ).reset_index(drop=True)
    return recurring[cols]


def detect_high_expense_outliers_iqr(
    df: pd.DataFrame,
    multiplier: float = config.IQR_MULTIPLIER,
    mode: str = "global",
    min_group_size: int = 5,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """
    Flag unusually high consumption expenses using Tukey's IQR method.

    Args:
        df: Profile-scoped transaction DataFrame.
        multiplier: Tukey fence multiplier `k` (1.5 = outlier, 3.0 = extreme outlier).
        mode:
          - 'global': single threshold computed across all consumption expenses.
          - 'category': separate IQR threshold computed per category (requires >= min_group_size).
        min_group_size: Minimum transactions per category when `mode='category'`.

    Returns:
        outliers_df: Flagged rows with Q1, Q3, IQR, upper_fence, and excess_above_fence.
        stats: Summary dictionary documenting exact statistical cutoffs used.
    """
    _inc, exp_df, _sav = split_income_expense(df)
    empty_cols = [
        "date",
        "description",
        "category",
        "amount",
        "payment_method",
        "q1",
        "q3",
        "iqr",
        "upper_fence",
        "excess_above_fence",
        "iqr_scope",
    ]
    if exp_df.empty or len(exp_df) < 4:
        return pd.DataFrame(columns=empty_cols), {
            "method": "Tukey IQR Upper Fence (Q3 + k * IQR)",
            "multiplier": multiplier,
            "mode": mode,
            "sample_size": int(len(exp_df)),
            "q1": 0.0,
            "q3": 0.0,
            "iqr": 0.0,
            "upper_fence": 0.0,
            "outlier_count": 0,
        }

    vals = exp_df["amount"].to_numpy(dtype=float)
    global_q1 = float(np.percentile(vals, 25))
    global_q3 = float(np.percentile(vals, 75))
    global_iqr = global_q3 - global_q1
    global_fence = global_q3 + multiplier * global_iqr

    if mode == "category":
        flagged_frames = []
        for cat_name, group in exp_df.groupby("category"):
            if len(group) < min_group_size:
                continue
            g_vals = group["amount"].to_numpy(dtype=float)
            q1 = float(np.percentile(g_vals, 25))
            q3 = float(np.percentile(g_vals, 75))
            iqr = q3 - q1
            if iqr <= 0:
                continue
            fence = q3 + multiplier * iqr
            high = group[group["amount"] > fence].copy()
            if not high.empty:
                high["q1"] = round(q1, 2)
                high["q3"] = round(q3, 2)
                high["iqr"] = round(iqr, 2)
                high["upper_fence"] = round(fence, 2)
                high["excess_above_fence"] = (high["amount"] - fence).round(2)
                high["iqr_scope"] = f"Category ({cat_name})"
                flagged_frames.append(high)
        outliers_df = pd.concat(flagged_frames, ignore_index=True) if flagged_frames else pd.DataFrame(columns=empty_cols)
    else:
        outliers_df = exp_df[exp_df["amount"] > global_fence].copy()
        if not outliers_df.empty:
            outliers_df["q1"] = round(global_q1, 2)
            outliers_df["q3"] = round(global_q3, 2)
            outliers_df["iqr"] = round(global_iqr, 2)
            outliers_df["upper_fence"] = round(global_fence, 2)
            outliers_df["excess_above_fence"] = (outliers_df["amount"] - global_fence).round(2)
            outliers_df["iqr_scope"] = "All Consumption Expenses"

    if not outliers_df.empty:
        outliers_df = outliers_df.sort_values("amount", ascending=False).reset_index(drop=True)
        outliers_df = outliers_df[[c for c in empty_cols if c in outliers_df.columns]]
    else:
        outliers_df = pd.DataFrame(columns=empty_cols)

    stats = {
        "method": "Tukey IQR Upper Fence (Q3 + k * IQR)",
        "multiplier": float(multiplier),
        "mode": mode,
        "sample_size": int(len(exp_df)),
        "q1": round(global_q1, 2),
        "q3": round(global_q3, 2),
        "iqr": round(global_iqr, 2),
        "upper_fence": round(global_fence, 2),
        "outlier_count": int(len(outliers_df)),
    }
    return outliers_df, stats
