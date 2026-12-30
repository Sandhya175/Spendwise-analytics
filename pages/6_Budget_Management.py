"""Page 6: Monthly Budget Management & Variance Alerts."""

from datetime import date

import streamlit as st

import config
from src import budget, database, visualizations
from src.theme import format_currency, render_hero, render_kpi_card, render_sidebar

st.set_page_config(page_title=f"Budget Management | {config.APP_NAME}", page_icon="🎯", layout="wide")

ctx = render_sidebar()
render_hero(
    title="Monthly Budget Management",
    subtitle="Set category budgets, track actual vs. planned spending, and trigger warnings at 80% and 100% utilization.",
    profile_name=ctx["profile_name"],
)

tx_df = database.get_transactions(ctx["profile_id"], source_filter=ctx["source_filter"])
budgets_df = database.get_budgets(ctx["profile_id"])

# Build month selector from transactions + budgets + current month
month_set = {date.today().strftime("%Y-%m")}
if not budgets_df.empty:
    month_set.update(budgets_df["month"].unique().tolist())
if not tx_df.empty:
    month_set.update(tx_df["date"].str.slice(0, 7).unique().tolist())
available_months = sorted(month_set, reverse=True)

selected_month = st.selectbox("Select Budget Month (YYYY-MM)", available_months, index=0)

perf_df = budget.evaluate_budget_performance(tx_df, budgets_df, month=selected_month)
totals = budget.summarize_budget_totals(perf_df)

# KPI Row
k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    render_kpi_card("Planned Budget", format_currency(totals["total_planned"]))
with k2:
    render_kpi_card("Actual Spent", format_currency(totals["total_actual"]), accent_color=config.THEME["expense"])
with k3:
    rem_col = config.THEME["income"] if totals["total_remaining"] >= 0 else config.THEME["expense"]
    render_kpi_card("Remaining", format_currency(totals["total_remaining"]), accent_color=rem_col)
with k4:
    u_col = (
        config.THEME["expense"]
        if totals["overall_utilization_pct"] > 100
        else config.THEME["warning"] if totals["overall_utilization_pct"] >= 80 else config.THEME["income"]
    )
    render_kpi_card("Utilization", f"{totals['overall_utilization_pct']:.1f}%", accent_color=u_col)
with k5:
    render_kpi_card(
        "Alerts (≥80% / >100%)",
        f"{totals['warning_count']} / {totals['exceeded_count']}",
        f"Overspent: {format_currency(totals['total_overspend'])}",
        accent_color=config.THEME["warning"],
    )

st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

# Warning banners when categories cross 80% or 100%
if not perf_df.empty:
    exceeded = perf_df[perf_df["status"] == "Exceeded"]
    warnings = perf_df[perf_df["status"] == "Warning"]
    if not exceeded.empty:
        cats = ", ".join(f"{r['category']} ({r['utilization_pct']:.0f}%)" for _, r in exceeded.iterrows())
        st.error(f"🚨 **Budget Exceeded (>100%):** {cats}")
    if not warnings.empty:
        cats = ", ".join(f"{r['category']} ({r['utilization_pct']:.0f}%)" for _, r in warnings.iterrows())
        st.warning(f"⚠️ **Approaching Limit (80%–100%):** {cats}")

tab_overview, tab_manage, tab_unbudgeted = st.tabs([
    "📊 Budget vs. Actual",
    "➕ Create / Update / Delete Budget",
    "🕵️ Unbudgeted Spending",
])

with tab_overview:
    if perf_df.empty:
        st.info(f"No budgets defined for **{ctx['profile_name']}** in **{selected_month}**. Add one in the next tab.")
    else:
        st.plotly_chart(
            visualizations.plotly_budget_vs_actual(perf_df, f"Budget vs. Actual — {selected_month}"),
            width="stretch",
        )
        st.dataframe(
            perf_df,
            width="stretch",
            hide_index=True,
            column_config={
                "planned_budget": st.column_config.NumberColumn("Planned", format=f"{config.CURRENCY_SYMBOL}%.2f"),
                "actual_spent": st.column_config.NumberColumn("Actual Spent", format=f"{config.CURRENCY_SYMBOL}%.2f"),
                "remaining_budget": st.column_config.NumberColumn("Remaining", format=f"{config.CURRENCY_SYMBOL}%.2f"),
                "overspend_amount": st.column_config.NumberColumn("Overspent", format=f"{config.CURRENCY_SYMBOL}%.2f"),
                "utilization_pct": st.column_config.ProgressColumn("Utilization %", min_value=0, max_value=150, format="%.1f%%"),
            },
        )

with tab_manage:
    cats_df = database.get_categories(transaction_type="Expense", financial_stage=ctx["financial_stage"])
    exp_cat_names = [
        c for c in cats_df["category_name"].tolist()
        if c.lower() != config.SAVINGS_CATEGORY_NAME.lower()
    ]
    if not exp_cat_names:
        exp_cat_names = ["Food", "Travel", "Shopping", "Entertainment", "Utilities"]

    with st.form("upsert_budget_form"):
        b1, b2, b3 = st.columns(3)
        with b1:
            b_month = st.text_input("Month (YYYY-MM)", value=selected_month)
        with b2:
            b_cat = st.selectbox("Expense Category", exp_cat_names)
        with b3:
            b_amt = st.number_input(f"Monthly Budget ({config.CURRENCY_SYMBOL})", min_value=1.0, value=2500.0, step=100.0)
        b_notes = st.text_input("Notes (optional)")
        if st.form_submit_button("💾 Save Monthly Budget", type="primary", width="stretch"):
            try:
                database.upsert_budget(
                    profile_id=ctx["profile_id"],
                    category=b_cat,
                    month=b_month.strip(),
                    monthly_budget=b_amt,
                    notes=b_notes,
                    is_sample=0,
                )
                st.success(f"Saved budget for **{b_cat}** in **{b_month}** ({format_currency(b_amt)}).")
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

    month_budgets = database.get_budgets(ctx["profile_id"], month=selected_month)
    if not month_budgets.empty:
        st.markdown(f"#### Existing Budgets for {selected_month}")
        del_map = {
            f"{r['category']} — {format_currency(float(r['monthly_budget']))} (ID #{int(r['budget_id'])})": int(r["budget_id"])
            for _, r in month_budgets.iterrows()
        }
        chosen = st.selectbox("Select Budget to Remove", list(del_map.keys()))
        if st.button("🗑️ Delete Selected Budget"):
            database.delete_budget(del_map[chosen], ctx["profile_id"])
            st.warning("Budget deleted.")
            st.rerun()

with tab_unbudgeted:
    unb_df = budget.find_unbudgeted_expenses(tx_df, budgets_df, month=selected_month)
    if unb_df.empty:
        st.success(f"All consumption expense categories in {selected_month} have a planned budget!")
    else:
        st.info("These categories had spending in the selected month without a budget target:")
        st.dataframe(unb_df, width="stretch", hide_index=True)
