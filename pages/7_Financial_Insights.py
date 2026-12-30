"""Page 7: Rule-Based Financial Insights & Behaviour Analysis."""

import streamlit as st

import config
from src import analysis, anomaly_detection, database, insights, visualizations
from src.theme import format_currency, render_hero, render_insight_card, render_kpi_card, render_sidebar

st.set_page_config(page_title=f"Financial Insights | {config.APP_NAME}", page_icon="💡", layout="wide")

ctx = render_sidebar()
render_hero(
    title="Financial Insights & Behaviour Analysis",
    subtitle=(
        "100% deterministic rule-based insights, recurring expense detection, essential vs. discretionary "
        "breakdown, savings trends, and Tukey IQR statistical outlier detection."
    ),
    profile_name=ctx["profile_name"],
    badges=["No LLM — Pure Python Rules", "Tukey IQR Statistics"],
)

tx_df = database.get_transactions(ctx["profile_id"], source_filter=ctx["source_filter"])
budgets_df = database.get_budgets(ctx["profile_id"])

if tx_df.empty:
    st.warning("No transactions found for the active profile and data scope.")
    st.stop()

tab_insights, tab_recurring, tab_outliers, tab_behaviour = st.tabs([
    "💡 Rule-Based Insights",
    "🔁 Recurring Expenses",
    "📐 Statistical Outliers (IQR)",
    "⚖️ Essential vs. Discretionary & Savings",
])

with tab_insights:
    st.markdown("#### Actionable Observations Computed from Your Filtered Data")
    ins_list = insights.generate_insights(tx_df, budgets_df, profile_name=ctx["profile_name"])
    for item in ins_list:
        render_insight_card(item["title"], item["message"], item["severity"], item["category"])
    st.caption(
        "Transparency note: Every statement above is calculated directly from SQLite records via "
        "deterministic Python rules in `src/insights.py`."
    )

with tab_recurring:
    min_months = st.slider("Minimum distinct months observed", min_value=2, max_value=10, value=2)
    rec_df = anomaly_detection.detect_recurring_expenses(tx_df, min_months=min_months)
    if rec_df.empty:
        st.info("No recurring commitments matched the selected threshold (distinct months & CV ≤ 0.30).")
    else:
        total_cycle = float(rec_df["avg_amount"].sum())
        r1, r2 = st.columns(2)
        with r1:
            render_kpi_card("Recurring Commitments Found", str(len(rec_df)), accent_color=config.THEME["accent_secondary"])
        with r2:
            render_kpi_card("Avg Combined Cycle Cost", format_currency(total_cycle), "Sum of average recurring amounts", accent_color=config.THEME["warning"])
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
        st.dataframe(rec_df, width="stretch", hide_index=True)
        st.caption(
            "Detection rule: Groups by normalized description + category across distinct calendar months "
            "and requires consistent amount dispersion (Coefficient of Variation CV = σ / μ ≤ 0.30)."
        )

with tab_outliers:
    st.markdown("#### Unusually High Expense Detection — Tukey IQR Fence Method")
    o1, o2 = st.columns(2)
    with o1:
        iqr_mode = st.radio(
            "IQR Scope",
            ["global", "category"],
            format_func=lambda m: "Global (All Consumption Expenses)" if m == "global" else "Per Category (≥5 transactions each)",
            horizontal=True,
        )
    with o2:
        multiplier = st.select_slider(
            "Fence Multiplier (k)",
            options=[1.5, 2.0, 2.5, 3.0],
            value=1.5,
            help="1.5 = Standard Tukey outlier fence; 3.0 = Extreme outlier fence.",
        )

    outliers_df, stats = anomaly_detection.detect_high_expense_outliers_iqr(
        tx_df,
        multiplier=multiplier,
        mode=iqr_mode,
    )

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        render_kpi_card("Q1 (25th %ile)", format_currency(stats["q1"]))
    with m2:
        render_kpi_card("Q3 (75th %ile)", format_currency(stats["q3"]))
    with m3:
        render_kpi_card("Upper Fence", format_currency(stats["upper_fence"]), f"Q3 + {multiplier} × IQR", accent_color=config.THEME["accent_cyan"])
    with m4:
        render_kpi_card("Flagged High Expenses", str(stats["outlier_count"]), f"Out of {stats['sample_size']} expenses", accent_color=config.THEME["expense"])

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    if outliers_df.empty:
        st.success("No expenses exceeded the documented statistical Upper Fence threshold.")
    else:
        st.dataframe(outliers_df, width="stretch", hide_index=True)

    st.caption(
        "Formula: **IQR = Q3 − Q1**, **Upper Fence = Q3 + k × IQR**. Normal purchases below the fence "
        "are intentionally NOT flagged as anomalies."
    )

with tab_behaviour:
    ed_df = analysis.essential_vs_discretionary_summary(tx_df)
    sav_df = analysis.savings_trend_summary(tx_df)

    c1, c2 = st.columns([1, 1.35])
    with c1:
        st.plotly_chart(visualizations.plotly_essential_vs_discretionary(ed_df), width="stretch")
        st.dataframe(ed_df, width="stretch", hide_index=True)
    with c2:
        st.plotly_chart(visualizations.plotly_savings_trend(sav_df), width="stretch")
        st.dataframe(sav_df, width="stretch", hide_index=True)
