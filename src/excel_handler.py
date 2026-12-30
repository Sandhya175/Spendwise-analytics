"""
Excel & CSV Import/Export Handler (OpenPyXL + Pandas) for SpendWise Analytics.

Supports:
  - Reading uploaded CSV, XLSX, and XLS files into Pandas DataFrames
  - Generating formatted multi-sheet downloadable Excel reports containing:
      1. Transactions
      2. Monthly Summary
      3. Category Summary
      4. Budget Performance
      5. Data Quality Report
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any, IO, Optional

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from src import analysis, budget, data_cleaning

HEADER_FILL = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
TITLE_FONT = Font(color="4C1D95", bold=True, size=13)


def read_uploaded_file(file_obj: IO[bytes] | Path | str, filename: str) -> pd.DataFrame:
    """Read a CSV or Excel file safely using Pandas and OpenPyXL."""
    lower = filename.lower()
    if lower.endswith(".csv"):
        return pd.read_csv(file_obj, dtype=str, keep_default_na=True)
    if lower.endswith(".xlsx") or lower.endswith(".xls"):
        return pd.read_excel(file_obj, engine="openpyxl", dtype=str)
    raise ValueError(f"Unsupported file type '{filename}'. Please upload a .csv or .xlsx file.")


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialize any DataFrame to UTF-8 CSV bytes for Streamlit downloads."""
    return df.to_csv(index=False).encode("utf-8")


def _style_worksheet(ws: Any, title: str | None = None) -> None:
    """Apply clean header styling, freeze panes, and auto-fitted column widths."""
    header_row = 1
    if title:
        ws.insert_rows(1, 2)
        ws.cell(row=1, column=1, value=title).font = TITLE_FONT
        header_row = 3

    for cell in ws[header_row]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")

    ws.freeze_panes = f"A{header_row + 1}"

    # Auto-fit column widths conservatively
    for col_idx, col_cells in enumerate(ws.iter_cols(min_row=header_row), start=1):
        max_len = 0
        for c in col_cells[:200]:
            val = "" if c.value is None else str(c.value)
            max_len = max(max_len, len(val))
        col_letter = get_column_letter(col_idx)
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 42)


def build_excel_report_bytes(
    transactions_df: pd.DataFrame,
    budgets_df: pd.DataFrame,
    profile_name: str,
    quality_report: Optional[dict[str, Any]] = None,
) -> bytes:
    """
    Build a polished, multi-sheet Excel workbook as in-memory bytes.

    Sheets:
      - Transactions
      - Monthly Summary
      - Category Summary
      - Budget Performance
      - Data Quality Report
    """
    buf = BytesIO()
    monthly_df = analysis.monthly_summary(transactions_df)
    cat_df = analysis.category_summary(transactions_df)
    perf_df = budget.evaluate_budget_performance(transactions_df, budgets_df)

    # Prepare Data Quality Report sheet
    if quality_report is not None:
        dq_rows = [
            ("Metric", "Value"),
            ("Rows Before Cleaning", quality_report.get("rows_before", 0)),
            ("Rows After Cleaning", quality_report.get("rows_after", 0)),
            ("Invalid Rows Removed", quality_report.get("invalid_rows_removed", 0)),
            ("Duplicates Removed", quality_report.get("duplicates_removed", 0)),
            ("Missing Values Handled", quality_report.get("missing_values_handled", 0)),
            ("Categories Normalized", quality_report.get("categories_normalized", 0)),
            ("Payment Methods Normalized", quality_report.get("payment_methods_normalized", 0)),
            ("Invalid Dates Rejected", quality_report.get("invalid_dates", 0)),
            ("Non-Numeric Amounts Rejected", quality_report.get("invalid_amounts", 0)),
            ("Negative/Zero Amounts Rejected", quality_report.get("negative_or_zero_amounts", 0)),
            ("Invalid Transaction Types", quality_report.get("invalid_transaction_types", 0)),
        ]
        dq_df = pd.DataFrame(dq_rows[1:], columns=dq_rows[0])
    else:
        snap = data_cleaning.compute_quality_snapshot(transactions_df)
        dq_df = pd.DataFrame([
            {"Metric": "Profile", "Value": profile_name},
            {"Metric": "Total Records Analyzed", "Value": snap["row_count"]},
            {"Metric": "Total Columns", "Value": snap["column_count"]},
            {"Metric": "Total Missing Cells", "Value": snap["total_missing_cells"]},
            {"Metric": "Exact Duplicate Rows", "Value": snap["exact_duplicates"]},
            {"Metric": "Synthetic Sample Rows", "Value": int(transactions_df["is_sample"].sum()) if "is_sample" in transactions_df.columns and not transactions_df.empty else 0},
            {"Metric": "User-Entered / Imported Rows", "Value": int((transactions_df["is_sample"] == 0).sum()) if "is_sample" in transactions_df.columns and not transactions_df.empty else 0},
        ])

    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        tx_export = transactions_df.copy() if not transactions_df.empty else pd.DataFrame(
            columns=["transaction_id", "date", "description", "category", "amount", "transaction_type", "payment_method", "financial_stage", "notes", "is_sample"]
        )
        tx_export.to_excel(writer, sheet_name="Transactions", index=False)
        monthly_df.to_excel(writer, sheet_name="Monthly Summary", index=False)
        cat_df.to_excel(writer, sheet_name="Category Summary", index=False)
        perf_df.to_excel(writer, sheet_name="Budget Performance", index=False)
        dq_df.to_excel(writer, sheet_name="Data Quality Report", index=False)

        _style_worksheet(writer.sheets["Transactions"], f"SpendWise Analytics — Transactions ({profile_name})")
        _style_worksheet(writer.sheets["Monthly Summary"], f"Monthly Financial Summary ({profile_name})")
        _style_worksheet(writer.sheets["Category Summary"], f"Category-Wise Expense Summary ({profile_name})")
        _style_worksheet(writer.sheets["Budget Performance"], f"Budget vs. Actual Performance ({profile_name})")
        _style_worksheet(writer.sheets["Data Quality Report"], f"Data Quality Summary ({profile_name})")

    buf.seek(0)
    return buf.getvalue()
