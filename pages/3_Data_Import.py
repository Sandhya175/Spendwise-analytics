"""Page 3: CSV & Excel Data Import (Preserving Original Files)."""

from datetime import datetime
from pathlib import Path
import uuid

import pandas as pd
import streamlit as st

import config
from src import data_cleaning, database, excel_handler
from src.theme import render_hero, render_kpi_card, render_sidebar

st.set_page_config(page_title=f"Data Import | {config.APP_NAME}", page_icon="📥", layout="wide")

ctx = render_sidebar()
render_hero(
    title="Import Transactions (CSV / Excel)",
    subtitle=(
        "Upload your own transaction spreadsheets. Original files are preserved untouched in data/raw/, "
        "cleaned in a separate Pandas pipeline, and imported strictly into the active profile."
    ),
    profile_name=ctx["profile_name"],
)

st.markdown("#### Expected Columns")
st.caption(
    "Required: `date`, `description`, `category`, `amount`, `transaction_type` (`Income` or `Expense`). "
    "Optional: `payment_method`, `financial_stage`, `notes`. Common aliases like `txn_date`, `narration`, `amt`, or `mode` are mapped automatically."
)

# Provide downloadable template & messy demo CSV
t1, t2 = st.columns(2)
with t1:
    template_df = pd.DataFrame([
        {
            "date": "2026-12-01",
            "description": "Sample Salary / Allowance",
            "category": "Salary" if ctx["financial_stage"] == "Working Professional" else "Pocket Money",
            "amount": 15000,
            "transaction_type": "Income",
            "payment_method": "Bank Transfer",
            "financial_stage": ctx["financial_stage"],
            "notes": "Template row",
        },
        {
            "date": "2026-12-02",
            "description": "Sample Lunch Expense",
            "category": "Food",
            "amount": 250,
            "transaction_type": "Expense",
            "payment_method": "UPI",
            "financial_stage": ctx["financial_stage"],
            "notes": "Template row",
        },
    ])
    st.download_button(
        "⬇️ Download Clean CSV Template",
        data=excel_handler.dataframe_to_csv_bytes(template_df),
        file_name="spendwise_import_template.csv",
        mime="text/csv",
        width="stretch",
    )
with t2:
    messy_path = config.SAMPLE_DATA_DIR / "messy_sample_for_cleaning_demo.csv"
    if messy_path.exists():
        st.download_button(
            "⬇️ Download Messy Demo CSV (Test Cleaning)",
            data=messy_path.read_bytes(),
            file_name="messy_sample_for_cleaning_demo.csv",
            mime="text/csv",
            width="stretch",
        )

st.divider()
uploaded_file = st.file_uploader("Upload CSV or Excel (.xlsx) file", type=["csv", "xlsx"])

opt1, opt2 = st.columns(2)
with opt1:
    remove_dups = st.checkbox("Remove exact duplicate rows", value=True)
with opt2:
    fill_cats = st.checkbox("Normalize missing/synonym categories & payment methods", value=True)

if uploaded_file is not None:
    try:
        raw_df = excel_handler.read_uploaded_file(uploaded_file, uploaded_file.name)
    except Exception as exc:
        st.error(f"Failed to read file: {exc}")
        st.stop()

    st.markdown("#### 1. Original Raw Preview (Unmodified)")
    st.dataframe(raw_df.head(15), width="stretch", hide_index=True)

    try:
        cleaned_df, rejected_df, report = data_cleaning.clean_transactions_dataframe(
            raw_df,
            default_financial_stage=ctx["financial_stage"],
            remove_duplicates=remove_dups,
            fill_missing_category=fill_cats,
            fill_missing_payment=fill_cats,
        )
    except Exception as exc:
        st.error(f"Validation error: {exc}")
        st.stop()

    st.markdown("#### 2. Before vs. After Quality Check")
    q1, q2, q3, q4 = st.columns(4)
    with q1:
        render_kpi_card("Raw Rows", str(report["rows_before"]))
    with q2:
        render_kpi_card("Clean & Valid", str(report["rows_after"]), accent_color=config.THEME["income"])
    with q3:
        render_kpi_card("Invalid Rejected", str(report["invalid_rows_removed"]), accent_color=config.THEME["expense"])
    with q4:
        render_kpi_card("Duplicates Removed", str(report["duplicates_removed"]), accent_color=config.THEME["warning"])

    st.markdown("#### 3. Cleaned Data Preview")
    st.dataframe(cleaned_df.head(20), width="stretch", hide_index=True)

    if not rejected_df.empty:
        with st.expander(f"⚠️ View {len(rejected_df)} Rejected / Duplicate Row(s)"):
            st.dataframe(rejected_df, width="stretch", hide_index=True)

    if st.button(
        f"✅ Import {len(cleaned_df)} Valid Transactions into '{ctx['profile_name']}'",
        type="primary",
        disabled=cleaned_df.empty,
        width="stretch",
    ):
        batch_id = f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        safe_name = Path(uploaded_file.name).name
        raw_save_path = config.RAW_DATA_DIR / f"{batch_id}_RAW_{safe_name}"
        clean_save_path = config.PROCESSED_DATA_DIR / f"{batch_id}_CLEAN.csv"

        # Preserve original raw uploaded bytes untouched
        raw_save_path.write_bytes(uploaded_file.getvalue())
        cleaned_df.to_csv(clean_save_path, index=False)

        source_type = "excel_import" if safe_name.lower().endswith((".xlsx", ".xls")) else "csv_import"
        # Tag financial_stage to active profile to guarantee profile isolation
        cleaned_df["financial_stage"] = ctx["financial_stage"]
        count = database.bulk_insert_transactions(
            profile_id=ctx["profile_id"],
            df=cleaned_df,
            is_sample=0,
            data_source=source_type,
            import_batch_id=batch_id,
        )
        database.record_import_log(
            batch_id=batch_id,
            profile_id=ctx["profile_id"],
            original_filename=safe_name,
            raw_file_path=str(raw_save_path),
            processed_file_path=str(clean_save_path),
            summary=report,
        )
        st.success(
            f"Successfully imported **{count}** clean transactions into **{ctx['profile_name']}**! "
            f"Original file preserved at `{raw_save_path.name}`."
        )
        st.rerun()

st.divider()
st.markdown("#### Import History (Audit Log)")
logs = database.get_import_logs(ctx["profile_id"])
if logs.empty:
    st.caption("No files have been imported into this profile yet.")
else:
    st.dataframe(logs, width="stretch", hide_index=True)
