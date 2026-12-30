"""
Data Cleaning & Validation Pipeline (Pandas) for SpendWise Analytics.

Preserves the original uploaded DataFrame untouched and produces:
  1. `cleaned_df`: validated, standardized, deduplicated transactions
  2. `rejected_df`: invalid rows with clear human-readable `error_reason`
  3. `quality_report`: before-and-after data quality statistics dictionary

Handles:
  - Column name normalization (case/space/synonym mapping)
  - Missing value detection and documented handling
  - Date format standardization (ISO YYYY-MM-DD)
  - Category & payment method normalization via synonym maps
  - Numeric validation (strips currency symbols & commas)
  - Negative / zero amount rejection
  - Invalid transaction_type detection
  - Exact duplicate transaction detection & removal
"""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd

import config

COLUMN_ALIASES = {
    "txn_date": "date",
    "transaction_date": "date",
    "timestamp": "date",
    "desc": "description",
    "details": "description",
    "merchant": "description",
    "narration": "description",
    "particulars": "description",
    "cat": "category",
    "expense_category": "category",
    "amt": "amount",
    "value": "amount",
    "price": "amount",
    "cost": "amount",
    "type": "transaction_type",
    "txn_type": "transaction_type",
    "dr_cr": "transaction_type",
    "payment": "payment_method",
    "payment_mode": "payment_method",
    "mode": "payment_method",
    "method": "payment_method",
    "stage": "financial_stage",
    "profile": "financial_stage",
    "note": "notes",
    "remarks": "notes",
    "comment": "notes",
}

STANDARD_COLUMNS = [
    "date",
    "description",
    "category",
    "amount",
    "transaction_type",
    "payment_method",
    "financial_stage",
    "notes",
]

TRANSACTION_TYPE_SYNONYMS = {
    "income": "Income",
    "credit": "Income",
    "cr": "Income",
    "inflow": "Income",
    "salary": "Income",
    "deposit": "Income",
    "expense": "Expense",
    "debit": "Expense",
    "dr": "Expense",
    "outflow": "Expense",
    "spend": "Expense",
    "spending": "Expense",
    "payment": "Expense",
}


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize header names (lowercase, underscores) and map common aliases."""
    renamed = {}
    for col in df.columns:
        key = re.sub(r"[^a-z0-9]+", "_", str(col).strip().lower()).strip("_")
        renamed[col] = COLUMN_ALIASES.get(key, key)
    return df.rename(columns=renamed)


def _normalize_category(value: Any) -> str:
    """Map messy category strings to canonical SpendWise categories."""
    if pd.isna(value) or str(value).strip() == "":
        return "Uncategorized"
    cleaned = re.sub(r"\s+", " ", str(value).strip())
    low = cleaned.lower()
    if low in config.CATEGORY_SYNONYMS:
        return config.CATEGORY_SYNONYMS[low]
    # Check if already matches a canonical category case-insensitively
    for canonical, _ctype, _sclass, _stage, _desc in config.DEFAULT_CATEGORIES:
        if canonical.lower() == low:
            return canonical
    return cleaned.title()


def _normalize_payment_method(value: Any) -> str:
    """Map payment method variants (e.g. GPay, PhonePe, NEFT) to standard values."""
    if pd.isna(value) or str(value).strip() == "":
        return "UPI"
    cleaned = re.sub(r"\s+", " ", str(value).strip())
    low = cleaned.lower()
    if low in config.PAYMENT_METHOD_SYNONYMS:
        return config.PAYMENT_METHOD_SYNONYMS[low]
    return cleaned.title()


def _clean_numeric_amount(value: Any) -> float:
    """Strip currency symbols/commas and parse into float; returns NaN if invalid."""
    if pd.isna(value):
        return np.nan
    raw = str(value).strip()
    if raw == "":
        return np.nan
    # Remove currency symbols (₹, $, €, £), commas, spaces, and trailing text like 'INR'
    cleaned = re.sub(r"[₹$€£,\s]", "", raw)
    cleaned = re.sub(r"(?i)^(inr|rs\.?|usd)", "", cleaned)
    try:
        return float(cleaned)
    except ValueError:
        return np.nan


def _parse_flexible_date(series: pd.Series) -> pd.Series:
    """Parse ISO, DD/MM/YYYY, YYYY/MM/DD, and mixed date strings safely."""
    iso_parsed = pd.to_datetime(series, format="mixed", errors="coerce", dayfirst=False)
    # Retry failed entries with dayfirst=True (common in Indian bank exports DD-MM-YYYY)
    failed_mask = iso_parsed.isna() & series.notna()
    if failed_mask.any():
        retry = pd.to_datetime(series[failed_mask], format="mixed", errors="coerce", dayfirst=True)
        iso_parsed.loc[failed_mask] = retry
    return iso_parsed


def compute_quality_snapshot(df: pd.DataFrame) -> dict[str, Any]:
    """Compute a compact data quality profile for before/after comparison."""
    work = df.copy()
    total_rows = len(work)
    missing_by_col = {
        col: int(work[col].isna().sum() + (work[col].astype(str).str.strip() == "").sum())
        for col in work.columns
    }
    total_missing = int(sum(missing_by_col.values()))
    duplicate_rows = int(work.duplicated().sum())

    return {
        "row_count": total_rows,
        "column_count": len(work.columns),
        "total_missing_cells": total_missing,
        "missing_by_column": missing_by_col,
        "exact_duplicates": duplicate_rows,
    }


def clean_transactions_dataframe(
    raw_df: pd.DataFrame,
    default_financial_stage: str = "Student",
    remove_duplicates: bool = True,
    fill_missing_category: bool = True,
    fill_missing_payment: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """
    Execute the complete Pandas cleaning and validation pipeline.

    Returns:
        cleaned_df: Validated records ready for database insertion or analysis.
        rejected_df: Rows that failed validation with an `error_reason` column.
        report: Dictionary summarizing before/after quality metrics and fixes.
    """
    if raw_df is None or raw_df.empty:
        empty_clean = pd.DataFrame(columns=STANDARD_COLUMNS)
        empty_rejected = pd.DataFrame(columns=STANDARD_COLUMNS + ["error_reason"])
        return empty_clean, empty_rejected, {
            "rows_before": 0,
            "rows_after": 0,
            "invalid_rows_removed": 0,
            "duplicates_removed": 0,
            "missing_values_handled": 0,
            "categories_normalized": 0,
            "payment_methods_normalized": 0,
            "invalid_dates": 0,
            "invalid_amounts": 0,
            "negative_or_zero_amounts": 0,
            "invalid_transaction_types": 0,
            "missing_descriptions": 0,
            "before_snapshot": compute_quality_snapshot(empty_clean),
            "after_snapshot": compute_quality_snapshot(empty_clean),
            "missing_summary": pd.DataFrame(columns=["Column", "Missing Before", "Missing After"]),
        }

    # Preserve original raw DataFrame completely unchanged
    working = normalize_columns(raw_df.copy())
    before_snapshot = compute_quality_snapshot(working)

    # Check required columns exist
    required = ["date", "amount", "transaction_type"]
    missing_req = [c for c in required if c not in working.columns]
    if missing_req:
        raise ValueError(
            f"Uploaded file is missing required column(s): {', '.join(missing_req)}. "
            "Expected at least: date, description, category, amount, transaction_type."
        )

    # Ensure optional columns exist
    for col in STANDARD_COLUMNS:
        if col not in working.columns:
            if col == "financial_stage":
                working[col] = default_financial_stage
            elif col == "notes":
                working[col] = ""
            else:
                working[col] = np.nan

    # Track transformations
    missing_values_handled = 0
    categories_normalized = 0
    payment_methods_normalized = 0

    # --- 1. Handle Description ---
    desc_raw = working["description"].copy()
    desc_clean = desc_raw.astype(str).str.strip().replace({"nan": "", "None": "", "NaT": ""})
    missing_desc_mask = desc_clean == ""
    working["description"] = desc_clean

    # --- 2. Normalize Category ---
    cat_before = working["category"].astype(str).str.strip().replace({"nan": "", "None": ""})
    if fill_missing_category:
        missing_cat_count = int((cat_before == "").sum())
        missing_values_handled += missing_cat_count
    working["category"] = working["category"].apply(_normalize_category)
    categories_normalized = int(
        ((cat_before != "") & (cat_before != working["category"])).sum()
    )

    # --- 3. Normalize Payment Method ---
    pay_before = working["payment_method"].astype(str).str.strip().replace({"nan": "", "None": ""})
    if fill_missing_payment:
        missing_pay_count = int((pay_before == "").sum())
        missing_values_handled += missing_pay_count
    working["payment_method"] = working["payment_method"].apply(_normalize_payment_method)
    payment_methods_normalized = int(
        ((pay_before != "") & (pay_before != working["payment_method"])).sum()
    )

    # --- 4. Standardize Financial Stage & Notes ---
    stage_clean = working["financial_stage"].astype(str).str.strip().replace({"nan": "", "None": ""})
    missing_values_handled += int((stage_clean == "").sum())
    working["financial_stage"] = np.where(stage_clean == "", default_financial_stage, stage_clean)
    working["notes"] = working["notes"].astype(str).str.strip().replace({"nan": "", "None": ""})

    # --- 5. Standardize Dates ---
    parsed_dates = _parse_flexible_date(working["date"])
    invalid_date_mask = parsed_dates.isna()
    working["date_parsed"] = parsed_dates
    working["date"] = parsed_dates.dt.strftime("%Y-%m-%d")

    # --- 6. Validate Numeric Amounts ---
    numeric_amounts = working["amount"].apply(_clean_numeric_amount)
    non_numeric_amt_mask = numeric_amounts.isna()
    non_positive_amt_mask = (~non_numeric_amt_mask) & (numeric_amounts <= 0)
    working["amount"] = numeric_amounts.round(2)

    # --- 7. Validate Transaction Type ---
    raw_type = working["transaction_type"].astype(str).str.strip().str.lower()
    mapped_type = raw_type.map(TRANSACTION_TYPE_SYNONYMS)
    invalid_type_mask = mapped_type.isna()
    working["transaction_type"] = mapped_type

    # --- 8. Compile Row-Level Validation Errors ---
    reasons: list[str] = []
    for idx in range(len(working)):
        row_errors = []
        if invalid_date_mask.iloc[idx]:
            row_errors.append("Invalid or missing date")
        if missing_desc_mask.iloc[idx]:
            row_errors.append("Missing description")
        if non_numeric_amt_mask.iloc[idx]:
            row_errors.append("Non-numeric or missing amount")
        elif non_positive_amt_mask.iloc[idx]:
            row_errors.append("Amount must be > 0 (negative/zero rejected)")
        if invalid_type_mask.iloc[idx]:
            row_errors.append("Invalid transaction_type (expected Income/Expense)")
        reasons.append("; ".join(row_errors))

    working["error_reason"] = reasons
    invalid_mask = working["error_reason"] != ""

    rejected_df = working.loc[invalid_mask, STANDARD_COLUMNS + ["error_reason"]].copy()
    valid_df = working.loc[~invalid_mask, STANDARD_COLUMNS].copy()

    # --- 9. Duplicate Detection on Valid Rows ---
    duplicates_removed = 0
    if remove_duplicates and not valid_df.empty:
        dedup_subset = ["date", "description", "category", "amount", "transaction_type", "payment_method"]
        dup_mask = valid_df.duplicated(subset=dedup_subset, keep="first")
        duplicates_removed = int(dup_mask.sum())
        if duplicates_removed > 0:
            dup_rows = valid_df.loc[dup_mask].copy()
            dup_rows["error_reason"] = "Duplicate transaction removed"
            rejected_df = pd.concat([rejected_df, dup_rows], ignore_index=True)
            valid_df = valid_df.loc[~dup_mask].copy()

    # Final type enforcement and chronological sorting
    valid_df = valid_df.reset_index(drop=True)
    valid_df["amount"] = valid_df["amount"].astype(float).round(2)
    if not valid_df.empty:
        valid_df = valid_df.sort_values("date", ascending=True).reset_index(drop=True)
    rejected_df = rejected_df.reset_index(drop=True)

    after_snapshot = compute_quality_snapshot(valid_df)

    # Build side-by-side missing value table for UI & Excel export
    missing_rows = []
    for col in STANDARD_COLUMNS:
        missing_rows.append({
            "Column": col,
            "Missing Before": before_snapshot["missing_by_column"].get(col, 0),
            "Missing After": after_snapshot["missing_by_column"].get(col, 0),
        })

    report: dict[str, Any] = {
        "rows_before": len(raw_df),
        "rows_after": len(valid_df),
        "invalid_rows_removed": int(invalid_mask.sum()),
        "duplicates_removed": duplicates_removed,
        "missing_values_handled": missing_values_handled,
        "categories_normalized": categories_normalized,
        "payment_methods_normalized": payment_methods_normalized,
        "invalid_dates": int(invalid_date_mask.sum()),
        "invalid_amounts": int(non_numeric_amt_mask.sum()),
        "negative_or_zero_amounts": int(non_positive_amt_mask.sum()),
        "invalid_transaction_types": int(invalid_type_mask.sum()),
        "missing_descriptions": int(missing_desc_mask.sum()),
        "before_snapshot": before_snapshot,
        "after_snapshot": after_snapshot,
        "missing_summary": pd.DataFrame(missing_rows),
    }

    return valid_df, rejected_df, report
