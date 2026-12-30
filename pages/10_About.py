"""Page 10: About Project, Methodology, Privacy & Sample Data Controls."""

import streamlit as st

import config
from src import database, sample_data
from src.theme import render_hero, render_sidebar

st.set_page_config(page_title=f"About Project | {config.APP_NAME}", page_icon="ℹ️", layout="wide")

ctx = render_sidebar()
render_hero(
    title=f"About {config.APP_NAME}",
    subtitle="Portfolio project architecture, methodology, privacy guarantee, and synthetic data controls.",
    profile_name=ctx["profile_name"],
)

c1, c2 = st.columns(2)
with c1:
    st.markdown(
        """
        ### Project Objective
        **SpendWise Analytics** is a portfolio-quality, end-to-end personal finance analytics platform
        built to demonstrate real-world **Fresher Data Analyst** skills:
        - Data modeling & normalized SQLite schema with foreign keys
        - Multi-profile data isolation (`Student` & `Working Professional`, extensible to more profiles)
        - Pandas data cleaning, validation, normalization & audit logging
        - Exploratory Data Analysis (EDA) & statistical outlier detection (Tukey IQR)
        - Budget variance analysis with 80% / 100% alert thresholds
        - 17 analytical SQL queries (CTEs, JOINs, subqueries, CASE WHEN, Window Functions)
        - Interactive Plotly, Matplotlib & Seaborn visualizations
        - Excel (.xlsx), PDF (ReportLab) & Power BI CSV reporting pipelines
        """
    )
with c2:
    st.markdown(
        """
        ### Technology Stack
        | Layer | Technologies |
        |---|---|
        | Language | Python 3.11+ (built on Python 3.13) |
        | Data Processing | Pandas, NumPy |
        | Database & SQL | SQLite 3, SQL (CTEs, Window Functions) |
        | Visualization | Plotly, Matplotlib, Seaborn |
        | Web Dashboard | Streamlit (Multipage) |
        | Reporting & BI | OpenPyXL, ReportLab, Power BI CSV exports |
        | Testing | Pytest |
        """
    )

st.divider()
st.markdown("### Privacy & Synthetic Data Policy")
st.warning(
    "• The initial **Student** and **Working Professional** datasets are **100% synthetic** and generated programmatically "
    "for learning, testing, and portfolio demonstration. Never present synthetic data as real personal records.  \n"
    "• SpendWise runs completely offline on your local machine using SQLite. It **never** asks for bank credentials, "
    "UPI PINs, card numbers, or sensitive personal identifiers."
)

st.markdown("### Sample Data & Profile Maintenance")
m1, m2 = st.columns(2)
with m1:
    if st.button("🔄 Reload / Reset Synthetic Sample Data (Both Profiles)", width="stretch"):
        res = sample_data.seed_database_with_sample_data(force_reload=True)
        st.success(f"Reloaded synthetic sample records: {res}")
        st.rerun()
with m2:
    if st.button(f"🧹 Remove Synthetic Sample Data from '{ctx['profile_name']}'", width="stretch"):
        removed = database.clear_sample_transactions(profile_id=ctx["profile_id"])
        st.warning(f"Removed {removed} synthetic sample transactions from **{ctx['profile_name']}**. User-entered records were kept intact.")
        st.rerun()
