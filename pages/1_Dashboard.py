"""Page 1: Dashboard / Financial Overview."""

import pandas as pd
import streamlit as st

import config
from src import analysis, database, visualizations
from src.theme import format_currency, render_hero, render_kpi_card, render_sidebar

st.set_page_config(page_title=f"Dashboard | {config.APP_NAME}", page_icon="📊", layout="wide")

ctx = render_sidebar()
render_hero(
    title="Financial Overview Dashboard",
    subtitle="Real-time KPIs, income vs. expense trends, category distribution, and recent activity.",
    profile_name=ctx["profile_name"],
    badges=[f"Scope: {ctx['source_label']}"],
)

raw_df = database.get_transactions(ctx["profile_id"], source_filter=ctx["source_filter"])

if raw_df.empty:
    st.warning(
        f"No transactions found for **{ctx['profile_name']}** under scope **{ctx['source_label']}**. "
        "Add transactions in **Transactions**, import a file in **Data Import**, or switch Data Scope to **All Records**."
    )
    st.stop()

# ---------------------------------------------------------------------------
# Filter Controls (Date Range, Financial Stage, Category)
# ---------------------------------------------------------------------------
raw_df["date_dt"] = pd.to_datetime(raw_df["date"])
min_date = raw_df["date_dt"].min().date()
max_date = raw_df["date_dt"].max().date()
all_categories = sorted(raw_df["category"].unique().tolist())
all_stages = sorted(raw_df["financial_stage"].unique().tolist())

with st.expander("🔍 Dashboard Filters", expanded=True):
    f1, f2, f3 = st.columns([2, 1.5, 2.5])
    with f1:
        date_range = st.date_input(
            "Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        )
    with f2:
        selected_stages = st.multiselect("Financial Stage", options=all_stages, default=all_stages)
    with f3:
        selected_categories = st.multiselect(
            "Categories (leave empty for all)",
            options=all_categories,
            default=[],
        )

start_d, end_d = (date_range[0], date_range[1]) if isinstance(date_range, (tuple, list)) and len(date_range) == 2 else (min_date, max_date)

mask = (raw_df["date_dt"].dt.date >= start_d) & (raw_df["date_dt"].dt.date <= end_d)
if selected_stages:
    mask &= raw_df["financial_stage"].isin(selected_stages)
if selected_categories:
    mask &= raw_df["category"].isin(selected_categories)

filtered_df = raw_df.loc[mask].drop(columns=["date_dt"]).copy()

if filtered_df.empty:
    st.warning("No transactions match the selected filters. Try broadening the date range or categories.")
    st.stop()

# ---------------------------------------------------------------------------
# KPI Cards Row
# ---------------------------------------------------------------------------
kpis = analysis.calculate_kpis(filtered_df)

k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    render_kpi_card(
        "Total Income",
        format_currency(kpis["total_income"]),
        f"{kpis['income_count']} inflow entries",
        accent_color=config.THEME["income"],
    )
with k2:
    render_kpi_card(
        "Total Expenses",
        format_currency(kpis["total_expenses"]),
        f"Excludes {format_currency(kpis['allocated_savings'])} SIP/FD",
        accent_color=config.THEME["expense"],
    )
with k3:
    ns_color = config.THEME["income"] if kpis["net_savings"] >= 0 else config.THEME["expense"]
    render_kpi_card(
        "Net Savings",
        format_currency(kpis["net_savings"]),
        f"Unallocated: {format_currency(kpis['unallocated_cash'])}",
        accent_color=ns_color,
    )
with k4:
    sr_color = (
        config.THEME["income"]
        if kpis["savings_rate"] >= 20
        else config.THEME["warning"] if kpis["savings_rate"] >= 0 else config.THEME["expense"]
    )
    render_kpi_card(
        "Savings Rate",
        f"{kpis['savings_rate']:.1f}%",
        f"Expense ratio: {kpis['expense_ratio']:.1f}%",
        accent_color=sr_color,
    )
with k5:
    render_kpi_card(
        "Avg Transaction",
        format_currency(kpis["avg_transaction"]),
        f"{kpis['transaction_count']} total records",
        accent_color=config.THEME["accent_cyan"],
    )

st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Primary Charts
# ---------------------------------------------------------------------------
monthly_df = analysis.monthly_summary(filtered_df)
cat_df = analysis.category_summary(filtered_df)

c_left, c_right = st.columns([1.65, 1])
with c_left:
    st.plotly_chart(visualizations.plotly_income_vs_expense_trend(monthly_df), width="stretch")
    st.caption("Income (green) vs. consumption expenses (rose), overlaid with net savings (violet line).")
with c_right:
    st.plotly_chart(visualizations.plotly_category_donut(cat_df), width="stretch")
    st.caption("Share of consumption expenses across categories (excludes dedicated Savings transfers).")

st.plotly_chart(visualizations.plotly_monthly_expense_bar(monthly_df), width="stretch")

# ---------------------------------------------------------------------------
# Recent Transactions Table
# ---------------------------------------------------------------------------
st.markdown("### Recent Transactions")
recent = filtered_df.head(15)[[
    "transaction_id",
    "date",
    "description",
    "category",
    "transaction_type",
    "amount",
    "payment_method",
    "is_sample",
    "notes",
]].copy()
recent["source_tag"] = recent["is_sample"].map({1: "Synthetic Sample", 0: "User"})
recent = recent.drop(columns=["is_sample"])
st.dataframe(
    recent,
    width="stretch",
    hide_index=True,
    column_config={
        "transaction_id": st.column_config.NumberColumn("ID", width="small"),
        "amount": st.column_config.NumberColumn(f"Amount ({config.CURRENCY_SYMBOL})", format=f"{config.CURRENCY_SYMBOL}%.2f"),
        "source_tag": st.column_config.TextColumn("Source"),
    },
)
