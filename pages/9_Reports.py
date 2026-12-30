"""Page 9: PDF Reports, Excel Workbooks & Power BI CSV Exports."""

from datetime import datetime

import pandas as pd
import streamlit as st

import config
from src import database, excel_handler, powerbi_export, report_generator
from src.theme import render_hero, render_sidebar

st.set_page_config(page_title=f"Reports & Exports | {config.APP_NAME}", page_icon="📄", layout="wide")

ctx = render_sidebar()
render_hero(
    title="Reports, Excel & Power BI Exports",
    subtitle="Generate downloadable PDF financial reports, styled multi-sheet Excel workbooks, and Power BI-compatible CSV datasets.",
    profile_name=ctx["profile_name"],
)

tx_df = database.get_transactions(ctx["profile_id"], source_filter=ctx["source_filter"])
budgets_df = database.get_budgets(ctx["profile_id"])
slug = ctx["profile_name"].lower().replace(" ", "_")

if tx_df.empty:
    st.warning("No transactions available under the active profile and data scope.")
    st.stop()

tx_df_dates = pd.to_datetime(tx_df["date"])
min_d = tx_df_dates.min().date()
max_d = tx_df_dates.max().date()

# Period filter for PDF & Excel reports
st.markdown("#### 1. Select Reporting Period")
r1, r2 = st.columns([2, 1.5])
with r1:
    dr = st.date_input("Reporting Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d)
start_d, end_d = (dr[0], dr[1]) if isinstance(dr, (tuple, list)) and len(dr) == 2 else (min_d, max_d)

filtered_tx = tx_df[(tx_df_dates.dt.date >= start_d) & (tx_df_dates.dt.date <= end_d)].copy()
period_label = f"{start_d.isoformat()} to {end_d.isoformat()}"

months_in_range = sorted(filtered_tx["date"].str.slice(0, 7).unique().tolist(), reverse=True)
with r2:
    b_month_opt = st.selectbox("Budget Month for PDF Table", ["All in Period"] + months_in_range, index=0)
selected_b_month = None if b_month_opt == "All in Period" else b_month_opt

st.divider()

# Three export columns
c_pdf, c_xlsx, c_pbi = st.columns(3)

with c_pdf:
    st.markdown("### 📑 PDF Summary Report")
    st.caption("Includes KPIs, embedded Matplotlib charts, top categories, budget performance, rule-based insights & methodology notes.")
    if st.button("Generate PDF Report", type="primary", width="stretch"):
        out_path = config.REPORTS_DIR / f"spendwise_{slug}_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
        pdf_bytes = report_generator.generate_pdf_report_bytes(
            transactions_df=filtered_tx,
            budgets_df=budgets_df,
            profile_name=ctx["profile_name"],
            period_label=period_label,
            budget_month=selected_b_month,
            save_to_path=out_path,
        )
        st.session_state["latest_pdf_bytes"] = pdf_bytes
        st.session_state["latest_pdf_name"] = out_path.name
        st.success(f"Generated `{out_path.name}`!")

    if "latest_pdf_bytes" in st.session_state:
        st.download_button(
            "⬇️ Download PDF Report",
            data=st.session_state["latest_pdf_bytes"],
            file_name=st.session_state["latest_pdf_name"],
            mime="application/pdf",
            width="stretch",
        )

with c_xlsx:
    st.markdown("### 📊 Excel Workbook (.xlsx)")
    st.caption("5 styled sheets: Transactions, Monthly Summary, Category Summary, Budget Performance, and Data Quality Report.")
    xlsx_bytes = excel_handler.build_excel_report_bytes(filtered_tx, budgets_df, ctx["profile_name"])
    st.download_button(
        "⬇️ Download Excel Workbook",
        data=xlsx_bytes,
        file_name=f"spendwise_{slug}_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )

with c_pbi:
    st.markdown("### 📐 Power BI CSV Bundle")
    st.caption("Refreshes the 5 CSV tables in `powerbi_export/` for Power BI Desktop.")
    pbi_scope = st.radio(
        "Export Scope",
        ["Active Profile Only", "All Profiles (Separated by profile_id)"],
        horizontal=False,
    )
    if st.button("Refresh powerbi_export/ CSVs", width="stretch"):
        pid = ctx["profile_id"] if pbi_scope == "Active Profile Only" else None
        written = powerbi_export.export_powerbi_bundle(
            profile_id=pid,
            source_filter=ctx["source_filter"],
        )
        st.success(f"Exported {len(written)} CSV files into `powerbi_export/`!")
        for fname in written:
            st.caption(f"✓ `{fname}`")

st.divider()
st.markdown("#### Current Files in `powerbi_export/`")
existing_csvs = sorted(config.POWERBI_EXPORT_DIR.glob("*.csv"))
if not existing_csvs:
    st.info("No Power BI CSV files exported yet. Click **Refresh powerbi_export/ CSVs** above.")
else:
    cols = st.columns(min(len(existing_csvs), 5))
    for col, path in zip(cols, existing_csvs):
        with col:
            size_kb = path.stat().st_size / 1024
            st.metric(path.name, f"{size_kb:.1f} KB")
            st.download_button(
                f"Download",
                data=path.read_bytes(),
                file_name=path.name,
                mime="text/csv",
                key=f"dl_{path.name}",
                width="stretch",
            )

st.caption(
    "Note: SpendWise exports clean Power BI-ready CSV datasets and provides a complete `docs/POWER_BI_GUIDE.md` "
    "with DAX measures and relationships. No `.pbix` binary file is generated automatically."
)
