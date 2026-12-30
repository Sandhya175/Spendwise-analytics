"""Page 5: Exploratory Data Analysis (Plotly, Matplotlib & Seaborn)."""

import streamlit as st

import config
from src import analysis, database, preprocessing, visualizations
from src.theme import format_currency, render_hero, render_kpi_card, render_sidebar

st.set_page_config(page_title=f"Expense Analysis | {config.APP_NAME}", page_icon="📈", layout="wide")

ctx = render_sidebar()
render_hero(
    title="Exploratory Data Analysis (EDA)",
    subtitle="Monthly & yearly trends, category rankings, MoM growth, weekday vs. weekend behaviour, Seaborn distributions, and payment method mix.",
    profile_name=ctx["profile_name"],
    badges=["Plotly", "Matplotlib", "Seaborn"],
)

tx_df = database.get_transactions(ctx["profile_id"], source_filter=ctx["source_filter"])
if tx_df.empty:
    st.warning("No transactions available for analysis under the selected profile and data scope.")
    st.stop()

_inc, exp_df, _sav = preprocessing.split_income_expense(tx_df)
desc_stats = analysis.describe_expense_distribution(tx_df)

# Statistical Snapshot Cards
s1, s2, s3, s4, s5 = st.columns(5)
with s1:
    render_kpi_card("Mean Expense", format_currency(desc_stats["mean"]), f"n = {desc_stats['count']}")
with s2:
    render_kpi_card("Median Expense", format_currency(desc_stats["median"]), "50th percentile", accent_color=config.THEME["accent_cyan"])
with s3:
    render_kpi_card("Std Deviation", format_currency(desc_stats["std"]), "Spread around mean")
with s4:
    render_kpi_card("IQR (Q3 − Q1)", format_currency(desc_stats["iqr"]), f"Q1: {format_currency(desc_stats['q1'])}", accent_color=config.THEME["accent_secondary"])
with s5:
    render_kpi_card("Max Expense", format_currency(desc_stats["max"]), f"Min: {format_currency(desc_stats['min'])}", accent_color=config.THEME["expense"])

st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

monthly_df = analysis.monthly_summary(tx_df)
yearly_df = analysis.yearly_summary(tx_df)
cat_df = analysis.category_summary(tx_df)
day_df = analysis.day_of_week_summary(tx_df)
wk_df = analysis.weekday_vs_weekend_summary(tx_df)
pay_df = analysis.payment_method_summary(tx_df)
savings_df = analysis.savings_trend_summary(tx_df)
ed_df = analysis.essential_vs_discretionary_summary(tx_df)

tab_trends, tab_cat, tab_patterns, tab_stats = st.tabs([
    "📆 Monthly & Yearly Trends",
    "🏷️ Category & Payment Mix",
    "🗓️ Day & Behaviour Patterns",
    "📊 Statistical Distributions (Seaborn)",
])

with tab_trends:
    st.plotly_chart(visualizations.plotly_income_vs_expense_trend(monthly_df), width="stretch")
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(visualizations.plotly_mom_growth(monthly_df), width="stretch")
        st.caption("MoM Expense Growth = ((Current Month − Previous Month) ÷ Previous Month) × 100.")
    with col2:
        st.plotly_chart(visualizations.plotly_savings_trend(savings_df), width="stretch")
        st.caption("3-Month Moving Average smooths out seasonal spikes (e.g., semester fees or festive shopping).")

    st.markdown("#### Yearly Summary")
    st.dataframe(yearly_df, width="stretch", hide_index=True)

    st.markdown("#### Monthly Breakdown Table")
    st.dataframe(monthly_df, width="stretch", hide_index=True)

with tab_cat:
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(visualizations.plotly_category_donut(cat_df, "Highest Spending Categories"), width="stretch")
    with c2:
        st.plotly_chart(visualizations.plotly_payment_methods(pay_df), width="stretch")

    st.markdown("#### Category Summary Table")
    st.dataframe(cat_df, width="stretch", hide_index=True)

    st.markdown("#### Category × Month Heatmap (Seaborn)")
    pivot_df = analysis.category_monthly_matrix(tx_df)
    fig_hm = visualizations.seaborn_category_month_heatmap(pivot_df)
    st.pyplot(fig_hm, width="stretch")

with tab_patterns:
    c1, c2 = st.columns([1.4, 1])
    with c1:
        st.plotly_chart(visualizations.plotly_weekday_weekend(day_df), width="stretch")
    with c2:
        st.plotly_chart(visualizations.plotly_essential_vs_discretionary(ed_df), width="stretch")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("#### Weekday vs. Weekend Summary")
        st.dataframe(wk_df, width="stretch", hide_index=True)
    with col_b:
        st.markdown("#### Essential vs. Discretionary Summary")
        st.dataframe(ed_df, width="stretch", hide_index=True)

with tab_stats:
    st.markdown("#### Expense Amount Distribution & Category Spread (Matplotlib + Seaborn)")
    fig_dist = visualizations.seaborn_expense_distribution(exp_df)
    st.pyplot(fig_dist, width="stretch")
    st.caption(
        "Right-skewed distributions are typical in personal finance: most daily transactions cluster at low amounts "
        "while occasional rent, fee, or festive purchases pull the **mean** above the **median**. "
        "In the boxplot, dots past the right whisker visually correspond to Tukey IQR outliers."
    )
