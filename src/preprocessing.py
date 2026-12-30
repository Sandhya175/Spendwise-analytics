"""
Feature Engineering & Analytical Preprocessing Module.

Transforms cleaned SQLite transaction DataFrames into analysis-ready datasets
by adding calendar features, weekday/weekend flags, spending classifications,
and explicit savings-transfer markers.
"""

from __future__ import annotations

import pandas as pd

import config

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def enrich_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add time-series and behavioral columns to a transaction DataFrame.

    Added columns:
      - `date_dt`: datetime64 timestamp
      - `year`: integer year (e.g., 2026)
      - `month`: ISO year-month string (e.g., '2026-03')
      - `month_name`: short label (e.g., 'Mar 2026')
      - `quarter`: string label (e.g., '2026-Q1')
      - `day_of_month`: 1..31
      - `day_name`: Monday..Sunday
      - `day_type`: 'Weekend' (Sat/Sun) or 'Weekday' (Mon-Fri)
      - `spending_class`: 'Income' | 'Essential' | 'Discretionary' | 'Savings'
      - `is_savings_transfer`: True when category == 'Savings'
    """
    if df is None or df.empty:
        return pd.DataFrame(
            columns=(
                list(df.columns) if df is not None else []
            )
            + [
                "date_dt",
                "year",
                "month",
                "month_name",
                "quarter",
                "day_of_month",
                "day_name",
                "day_type",
                "spending_class",
                "is_savings_transfer",
            ]
        )

    out = df.copy()
    out["date_dt"] = pd.to_datetime(out["date"], errors="coerce")
    out["amount"] = pd.to_numeric(out["amount"], errors="coerce").fillna(0.0)

    out["year"] = out["date_dt"].dt.year
    out["month"] = out["date_dt"].dt.strftime("%Y-%m")
    out["month_name"] = out["date_dt"].dt.strftime("%b %Y")
    out["quarter"] = out["date_dt"].dt.year.astype(str) + "-Q" + out["date_dt"].dt.quarter.astype(str)
    out["day_of_month"] = out["date_dt"].dt.day
    out["day_name"] = out["date_dt"].dt.day_name()
    out["day_type"] = out["date_dt"].dt.dayofweek.apply(lambda d: "Weekend" if d >= 5 else "Weekday")

    # Fill spending_class if missing (e.g. when enriching freshly imported DataFrames)
    if "spending_class" not in out.columns:
        def _infer_class(row: pd.Series) -> str:
            if row["transaction_type"] == "Income":
                return "Income"
            return config.CATEGORY_CLASS_MAP.get(row["category"], "Discretionary")

        out["spending_class"] = out.apply(_infer_class, axis=1)

    out["is_savings_transfer"] = (
        (out["transaction_type"] == "Expense")
        & (out["category"].str.lower() == config.SAVINGS_CATEGORY_NAME.lower())
    )
    return out


def split_income_expense(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Split enriched transactions into three non-overlapping subsets:
      1. `income_df`: transaction_type == 'Income'
      2. `expense_df`: consumption expenses (transaction_type == 'Expense' AND NOT Savings transfer)
      3. `savings_transfer_df`: dedicated allocated Savings transfers (category == 'Savings')

    Separating Savings transfers prevents double-counting transfers into SIPs/FDs
    as consumption expenditure.
    """
    enriched = enrich_transactions(df)
    if enriched.empty:
        return enriched.copy(), enriched.copy(), enriched.copy()

    income_df = enriched[enriched["transaction_type"] == "Income"].copy()
    savings_transfer_df = enriched[enriched["is_savings_transfer"]].copy()
    expense_df = enriched[
        (enriched["transaction_type"] == "Expense") & (~enriched["is_savings_transfer"])
    ].copy()
    return income_df, expense_df, savings_transfer_df
