"""
SpendWise Analytics — Streamlit Application Entry Point.

Run with:
    streamlit run app.py
"""

import streamlit as st

import config
from src import analysis, database
from src.theme import format_currency, render_hero, render_kpi_card, render_sidebar

st.set_page_config(
    page_title=f"{config.APP_NAME} — Personal Finance Intelligence",
    page_icon="💜",
    layout="wide",
    initial_sidebar_state="expanded",
)

ctx = render_sidebar()

render_hero(
    title=f"Welcome to {config.APP_NAME}",
    subtitle=(
        "An end-to-end Personal Finance & Expense Intelligence platform built with Python, "
        "Pandas, NumPy, SQLite, SQL, Matplotlib, Seaborn, Plotly, OpenPyXL, ReportLab & Power BI exports."
    ),
    profile_name=ctx["profile_name"],
    badges=[f"Scope: {ctx['source_label']}", "v" + config.APP_VERSION],
)

st.info(
    f"**Active Profile:** `{ctx['profile_name']}` ({ctx['financial_stage']}) — {ctx['description']}  \n"
    "Switch between **Student** and **Working Professional** (or create a new profile) in the sidebar. "
    "All dashboards, budgets, reports, and analytical calculations stay strictly isolated per profile."
)

# Live Snapshot KPIs for Active Profile
tx_df = database.get_transactions(ctx["profile_id"], source_filter=ctx["source_filter"])
kpis = analysis.calculate_kpis(tx_df)

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card(
        "Total Income",
        format_currency(kpis["total_income"]),
        f"{kpis['income_count']} inflow transactions",
        accent_color=config.THEME["income"],
    )
with c2:
    render_kpi_card(
        "Consumption Expenses",
        format_currency(kpis["total_expenses"]),
        f"{kpis['expense_count']} expense transactions",
        accent_color=config.THEME["expense"],
    )
with c3:
    render_kpi_card(
        "Net Savings",
        format_currency(kpis["net_savings"]),
        f"Allocated SIP/FD: {format_currency(kpis['allocated_savings'])}",
        accent_color=config.THEME["accent_secondary"],
    )
with c4:
    sr_color = config.THEME["income"] if kpis["savings_rate"] >= 20 else config.THEME["warning"]
    render_kpi_card(
        "Savings Rate",
        f"{kpis['savings_rate']:.1f}%",
        f"Top category: {kpis['top_category']}",
        accent_color=sr_color,
    )

st.markdown("### Navigate Modules")
col1, col2, col3 = st.columns(3)
with col1:
    st.markdown(
        """
        **📊 Core Analytics**
        - **1 Dashboard** — KPIs, trends, category breakdown & recent ledger
        - **5 Expense Analysis** — MoM growth, heatmaps, Seaborn distributions, weekday vs. weekend
        - **7 Financial Insights** — Rule-based insights, recurring bills & IQR outlier detection
        """
    )
with col2:
    st.markdown(
        """
        **🗂️ Data Engineering**
        - **2 Transactions** — Add, edit, delete, search & export transactions
        - **3 Data Import** — Upload CSV/Excel while preserving raw original files
        - **4 Data Cleaning** — Pandas validation, normalization & before/after quality audit
        """
    )
with col3:
    st.markdown(
        """
        **🏦 Planning, SQL & BI**
        - **6 Budget Management** — Monthly targets with 80% / 100% alert indicators
        - **8 SQL Analytics** — 17 documented SQLite queries (CTEs, JOINs, Window functions)
        - **9 Reports** — Downloadable PDF, Excel workbook & Power BI CSV exports
        """
    )

st.divider()
st.markdown(
    """
    #### Privacy & Synthetic Data Notice
    - Pre-loaded **Student** and **Working Professional** datasets are **100% synthetic** (generated programmatically for 12 months) and tagged with `is_sample = 1`.
    - This application runs **100% locally** on SQLite — it never asks for bank passwords, card numbers, OTPs, or sensitive PII.
    - Use the **Data Scope** filter in the sidebar anytime to hide synthetic sample data and view only your own records.
    """
)
