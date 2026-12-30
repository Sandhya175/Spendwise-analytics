"""
Power BI CSV Export Module for SpendWise Analytics.

Generates five clean, star-schema-friendly CSV files inside `powerbi_export/`:
  1. transactions.csv
  2. monthly_summary.csv
  3. category_summary.csv
  4. budget_performance.csv
  5. savings_summary.csv

Every row retains `profile_id` and `profile_name` so Power BI slicers can
isolate Student vs. Working Professional views cleanly without mixing data.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

import config
from src import analysis, budget, database


def export_powerbi_bundle(
    profile_id: Optional[int] = None,
    output_dir: Path = config.POWERBI_EXPORT_DIR,
    db_path: Path | str = config.DB_PATH,
    source_filter: str = "all",
) -> dict[str, Path]:
    """
    Export Power BI-compatible CSV datasets.

    If `profile_id` is given, exports only that single profile.
    If `profile_id` is None, computes summaries separately PER profile and
    concatenates them with `profile_id` / `profile_name` keys so Student and
    Working Professional totals are never accidentally blended.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    profiles_df = database.get_profiles(db_path=db_path)
    if profile_id is not None:
        profiles_df = profiles_df[profiles_df["profile_id"] == int(profile_id)]

    tx_frames: list[pd.DataFrame] = []
    monthly_frames: list[pd.DataFrame] = []
    cat_frames: list[pd.DataFrame] = []
    budget_frames: list[pd.DataFrame] = []
    savings_frames: list[pd.DataFrame] = []

    for _, prof in profiles_df.iterrows():
        pid = int(prof["profile_id"])
        pname = str(prof["profile_name"])
        tx = database.get_transactions(pid, source_filter=source_filter, db_path=db_path)
        bg = database.get_budgets(pid, db_path=db_path)

        if not tx.empty:
            tx_clean = tx[[
                "transaction_id", "profile_id", "profile_name", "date",
                "description", "category", "spending_class", "amount",
                "transaction_type", "payment_method", "financial_stage",
                "notes", "is_sample", "data_source",
            ]].copy()
            tx_frames.append(tx_clean)

            m = analysis.monthly_summary(tx)
            m.insert(0, "profile_name", pname)
            m.insert(0, "profile_id", pid)
            monthly_frames.append(m)

            c = analysis.category_summary(tx)
            c.insert(0, "profile_name", pname)
            c.insert(0, "profile_id", pid)
            cat_frames.append(c)

            s = analysis.savings_trend_summary(tx)
            s.insert(0, "profile_name", pname)
            s.insert(0, "profile_id", pid)
            savings_frames.append(s)

        if not bg.empty:
            bp = budget.evaluate_budget_performance(tx, bg)
            if not bp.empty:
                bp.insert(0, "profile_name", pname)
                bp.insert(0, "profile_id", pid)
                budget_frames.append(bp)

    def _safe_concat(frames: list[pd.DataFrame], fallback_cols: list[str]) -> pd.DataFrame:
        return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=fallback_cols)

    tables = {
        "transactions.csv": _safe_concat(
            tx_frames,
            [
                "transaction_id", "profile_id", "profile_name", "date",
                "description", "category", "spending_class", "amount",
                "transaction_type", "payment_method", "financial_stage",
                "notes", "is_sample", "data_source",
            ],
        ),
        "monthly_summary.csv": _safe_concat(
            monthly_frames,
            [
                "profile_id", "profile_name", "month", "month_name",
                "total_income", "total_expenses", "allocated_savings",
                "net_savings", "savings_rate", "expense_count",
                "avg_expense", "mom_expense_growth_pct",
            ],
        ),
        "category_summary.csv": _safe_concat(
            cat_frames,
            [
                "profile_id", "profile_name", "category", "spending_class",
                "total_amount", "transaction_count", "avg_amount",
                "median_amount", "max_amount", "share_pct",
            ],
        ),
        "budget_performance.csv": _safe_concat(
            budget_frames,
            [
                "profile_id", "profile_name", "month", "category",
                "planned_budget", "actual_spent", "remaining_budget",
                "utilization_pct", "overspend_amount", "status",
            ],
        ),
        "savings_summary.csv": _safe_concat(
            savings_frames,
            [
                "profile_id", "profile_name", "month", "month_name",
                "net_savings", "allocated_savings", "savings_rate",
                "cumulative_savings", "rolling_3m_savings_rate",
            ],
        ),
    }

    written: dict[str, Path] = {}
    for filename, df in tables.items():
        path = output_dir / filename
        df.to_csv(path, index=False, encoding="utf-8-sig")
        written[filename] = path

    return written
