"""Page 4: Interactive Data Cleaning & Quality Audit Lab."""

import pandas as pd
import streamlit as st

import config
from src import data_cleaning, database, excel_handler
from src.theme import render_hero, render_kpi_card, render_sidebar

st.set_page_config(page_title=f"Data Cleaning | {config.APP_NAME}", page_icon="🧹", layout="wide")

ctx = render_sidebar()
render_hero(
    title="Data Cleaning & Quality Report",
    subtitle="Inspect missing values, duplicates, invalid dates, negative amounts, and category normalization before & after Pandas cleaning.",
    profile_name=ctx["profile_name"],
)

mode = st.radio(
    "Choose Dataset to Audit",
    [
        "Demo Messy CSV (Recommended for Testing)",
        "Upload Your Own CSV / Excel",
        f"Current Database Records ({ctx['profile_name']})",
    ],
    horizontal=True,
)

raw_df = pd.DataFrame()
dataset_label = ""

if mode == "Demo Messy CSV (Recommended for Testing)":
    messy_path = config.SAMPLE_DATA_DIR / "messy_sample_for_cleaning_demo.csv"
    if messy_path.exists():
        raw_df = pd.read_csv(messy_path, dtype=str)
        dataset_label = "messy_sample_for_cleaning_demo.csv"
    else:
        st.warning("Demo messy CSV not found. Re-seed sample data on the About page.")
elif mode == "Upload Your Own CSV / Excel":
    up = st.file_uploader("Upload file for cleaning preview (does NOT modify the database)", type=["csv", "xlsx"])
    if up is not None:
        raw_df = excel_handler.read_uploaded_file(up, up.name)
        dataset_label = up.name
else:
    raw_df = database.get_transactions(ctx["profile_id"], source_filter=ctx["source_filter"])
    dataset_label = f"{ctx['profile_name']} SQLite table"

if raw_df.empty:
    st.info("Select or upload a dataset above to run the Pandas data quality audit.")
    st.stop()

st.markdown(f"#### Auditing: `{dataset_label}`")
cleaned_df, rejected_df, report = data_cleaning.clean_transactions_dataframe(
    raw_df,
    default_financial_stage=ctx["financial_stage"],
    remove_duplicates=True,
)

# Before vs After KPIs
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    render_kpi_card("Rows Before", str(report["rows_before"]))
with c2:
    render_kpi_card("Rows After", str(report["rows_after"]), accent_color=config.THEME["income"])
with c3:
    render_kpi_card("Invalid Dropped", str(report["invalid_rows_removed"]), accent_color=config.THEME["expense"])
with c4:
    render_kpi_card("Duplicates Dropped", str(report["duplicates_removed"]), accent_color=config.THEME["warning"])
with c5:
    render_kpi_card(
        "Labels Normalized",
        str(report["categories_normalized"] + report["payment_methods_normalized"]),
        f"Cat: {report['categories_normalized']} | Pay: {report['payment_methods_normalized']}",
        accent_color=config.THEME["accent_secondary"],
    )

st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

# Breakdown of validation issues detected
col_l, col_r = st.columns(2)
with col_l:
    st.markdown("#### Missing Values: Before vs. After")
    st.dataframe(report["missing_summary"], width="stretch", hide_index=True)
with col_r:
    st.markdown("#### Validation Error Breakdown")
    err_df = pd.DataFrame([
        {"Check": "Invalid / Unparseable Dates", "Rows Flagged": report["invalid_dates"]},
        {"Check": "Missing Descriptions", "Rows Flagged": report["missing_descriptions"]},
        {"Check": "Non-Numeric / Missing Amounts", "Rows Flagged": report["invalid_amounts"]},
        {"Check": "Negative or Zero Amounts", "Rows Flagged": report["negative_or_zero_amounts"]},
        {"Check": "Invalid Transaction Types", "Rows Flagged": report["invalid_transaction_types"]},
        {"Check": "Exact Duplicate Transactions", "Rows Flagged": report["duplicates_removed"]},
    ])
    st.dataframe(err_df, width="stretch", hide_index=True)

t_raw, t_clean, t_rej = st.tabs(["📄 Before (Raw)", "✅ After (Cleaned)", "🚫 Rejected / Duplicates"])
with t_raw:
    st.dataframe(raw_df, width="stretch", hide_index=True)
with t_clean:
    st.dataframe(cleaned_df, width="stretch", hide_index=True)
    if not cleaned_df.empty:
        st.download_button(
            "⬇️ Download Cleaned CSV",
            data=excel_handler.dataframe_to_csv_bytes(cleaned_df),
            file_name="spendwise_cleaned_output.csv",
            mime="text/csv",
        )
with t_rej:
    if rejected_df.empty:
        st.success("Zero invalid or duplicate rows found!")
    else:
        st.dataframe(rejected_df, width="stretch", hide_index=True)
