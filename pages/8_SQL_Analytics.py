"""Page 8: SQL Analytics Console (SQLite — 17 Documented Queries)."""

import re

import streamlit as st

import config
from src import database, excel_handler
from src.theme import render_hero, render_sidebar

st.set_page_config(page_title=f"SQL Analytics | {config.APP_NAME}", page_icon="🗄️", layout="wide")

ctx = render_sidebar()
render_hero(
    title="SQL Analytics Workbench",
    subtitle="Explore 17 documented SQLite queries featuring JOINs, CTEs, subqueries, CASE WHEN, and Window Functions.",
    profile_name=ctx["profile_name"],
    badges=["SQLite 3", "Read-Only Safe Mode"],
)


def _load_named_queries() -> dict[str, dict[str, str]]:
    """Parse `-- @query: Title | Scope | Description` blocks from `sql/analysis_queries.sql`."""
    content = config.ANALYSIS_SQL_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        r"--\s*@query:\s*(?P<title>[^|\n]+)\|\s*(?P<scope>[^|\n]+)\|\s*(?P<desc>[^\n]+)\n(?P<sql>.*?)(?=--\s*@query:|\Z)",
        re.DOTALL,
    )
    queries: dict[str, dict[str, str]] = {}
    for m in pattern.finditer(content):
        title = m.group("title").strip()
        queries[title] = {
            "scope": m.group("scope").strip(),
            "description": m.group("desc").strip(),
            "sql": m.group("sql").strip(),
        }
    return queries


queries = _load_named_queries()
query_titles = list(queries.keys())

tab_library, tab_custom = st.tabs(["📚 Pre-Built Analytical Queries (17)", "⌨️ Run Custom SELECT Query"])

with tab_library:
    selected_title = st.selectbox("Choose a SQL Query", query_titles)
    meta = queries[selected_title]
    is_cross_profile = "cross-profile" in meta["scope"].lower()

    if is_cross_profile:
        st.warning(
            "**Cross-Profile Comparison Query:** This query intentionally compares **Student vs. Working Professional** "
            "side by side (it does not mix their records into a single total)."
        )
    else:
        st.info(f"**Profile Scoped:** Automatically filtered to `profile_id = {ctx['profile_id']}` (**{ctx['profile_name']}**).")

    st.markdown(f"**What this query demonstrates:** {meta['description']}")

    # Inject active profile_id placeholder cleanly for display & execution
    runnable_sql = meta["sql"].replace(":profile_id", str(ctx["profile_id"]))
    st.code(runnable_sql, language="sql")

    if st.button("▶️ Execute Query", type="primary"):
        try:
            result_df = database.run_select_query(runnable_sql)
            st.success(f"Returned **{len(result_df)}** row(s).")
            st.dataframe(result_df, width="stretch", hide_index=True)
            if not result_df.empty:
                st.download_button(
                    "⬇️ Download Query Result (CSV)",
                    data=excel_handler.dataframe_to_csv_bytes(result_df),
                    file_name="spendwise_sql_result.csv",
                    mime="text/csv",
                )
        except Exception as exc:
            st.error(f"SQL execution error: {exc}")

with tab_custom:
    st.caption(
        f"Available tables: `profiles`, `categories`, `transactions`, `budgets`, `import_logs`. "
        f"Active profile_id = **{ctx['profile_id']}**. Only read-only `SELECT` / `WITH` queries are permitted."
    )
    default_sql = (
        f"SELECT category, COUNT(*) AS txns, ROUND(SUM(amount), 2) AS total_spent\n"
        f"FROM transactions\n"
        f"WHERE profile_id = {ctx['profile_id']}\n"
        f"  AND transaction_type = 'Expense'\n"
        f"  AND category <> 'Savings'\n"
        f"GROUP BY category\n"
        f"ORDER BY total_spent DESC;"
    )
    user_sql = st.text_area("Write SQL Query", value=default_sql, height=180)
    if st.button("▶️ Run Custom SQL"):
        try:
            res = database.run_select_query(user_sql)
            st.success(f"Returned **{len(res)}** row(s).")
            st.dataframe(res, width="stretch", hide_index=True)
        except Exception as exc:
            st.error(f"Query rejected or failed: {exc}")
