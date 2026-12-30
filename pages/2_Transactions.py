"""Page 2: Transaction Management (Add, Edit, Delete, Search, Export)."""

from datetime import date

import streamlit as st

import config
from src import database, excel_handler
from src.theme import format_currency, render_hero, render_sidebar

st.set_page_config(page_title=f"Transactions | {config.APP_NAME}", page_icon="💳", layout="wide")

ctx = render_sidebar()
render_hero(
    title="Transaction Management",
    subtitle="Add, edit, delete, search, filter, and export transactions strictly scoped to the active profile.",
    profile_name=ctx["profile_name"],
    badges=[f"Stage: {ctx['financial_stage']}"],
)

tab_view, tab_add, tab_edit, tab_export = st.tabs([
    "📋 View & Search",
    "➕ Add Transaction",
    "✏️ Edit / Delete",
    "📤 Export",
])

# Helper for profile-appropriate categories
def _category_options(txn_type: str) -> list[str]:
    cats_df = database.get_categories(transaction_type=txn_type, financial_stage=ctx["financial_stage"])
    names = cats_df["category_name"].tolist()
    if not names:
        names = database.get_categories(transaction_type=txn_type)["category_name"].tolist()
    return names + ["+ Custom Category"]

# ---------------------------------------------------------------------------
# TAB 1: VIEW & SEARCH
# ---------------------------------------------------------------------------
with tab_view:
    tx_df = database.get_transactions(ctx["profile_id"], source_filter=ctx["source_filter"])
    if tx_df.empty:
        st.info("No transactions recorded yet for this profile and data scope.")
    else:
        c1, c2, c3 = st.columns([2.2, 1.2, 1.6])
        with c1:
            search_q = st.text_input("Search description, category, or notes", placeholder="e.g., Food, Rent, Netflix...")
        with c2:
            type_filter = st.selectbox("Type", ["All", "Income", "Expense"])
        with c3:
            cat_filter = st.multiselect("Category", sorted(tx_df["category"].unique().tolist()))

        filtered = database.get_transactions(
            profile_id=ctx["profile_id"],
            categories=cat_filter if cat_filter else None,
            transaction_type=type_filter if type_filter != "All" else None,
            source_filter=ctx["source_filter"],
            search_text=search_q,
        )

        st.caption(
            f"Showing **{len(filtered)}** transaction(s) | "
            f"Total shown: **{format_currency(filtered['amount'].sum() if not filtered.empty else 0.0)}**"
        )

        display_df = filtered[[
            "transaction_id", "date", "description", "category", "spending_class",
            "amount", "transaction_type", "payment_method", "data_source", "notes",
        ]].copy()
        st.dataframe(
            display_df,
            width="stretch",
            hide_index=True,
            column_config={
                "transaction_id": st.column_config.NumberColumn("ID", width="small"),
                "amount": st.column_config.NumberColumn(f"Amount ({config.CURRENCY_SYMBOL})", format=f"{config.CURRENCY_SYMBOL}%.2f"),
            },
        )

# ---------------------------------------------------------------------------
# TAB 2: ADD TRANSACTION
# ---------------------------------------------------------------------------
with tab_add:
    st.markdown(f"#### New Transaction for **{ctx['profile_name']}**")
    txn_type = st.radio("Transaction Type", ["Expense", "Income"], horizontal=True, key="add_txn_type")
    cat_choices = _category_options(txn_type)

    with st.form("add_transaction_form", clear_on_submit=True):
        a1, a2, a3 = st.columns(3)
        with a1:
            t_date = st.date_input("Date", value=date.today())
            t_amount = st.number_input(f"Amount ({config.CURRENCY_SYMBOL})", min_value=0.01, step=50.0, format="%.2f")
        with a2:
            t_cat = st.selectbox("Category", cat_choices)
            t_custom_cat = st.text_input("Custom Category Name (if selected above)", placeholder="e.g., Pet Care")
        with a3:
            t_payment = st.selectbox("Payment Method", list(config.VALID_PAYMENT_METHODS))
            t_stage = st.text_input("Financial Stage", value=ctx["financial_stage"], disabled=True)

        t_desc = st.text_input("Description", placeholder="e.g., Canteen Lunch / Monthly Salary Credit")
        t_notes = st.text_area("Notes (optional)", placeholder="Additional context (never enter card numbers or credentials)")

        submitted = st.form_submit_button("💾 Save Transaction", type="primary", width="stretch")
        if submitted:
            chosen_cat = t_custom_cat.strip() if t_cat == "+ Custom Category" else t_cat
            try:
                new_id = database.add_transaction(
                    profile_id=ctx["profile_id"],
                    date_str=t_date.isoformat(),
                    description=t_desc,
                    category=chosen_cat,
                    amount=t_amount,
                    transaction_type=txn_type,
                    payment_method=t_payment,
                    financial_stage=ctx["financial_stage"],
                    notes=t_notes,
                    is_sample=0,
                    data_source="manual",
                )
                st.success(f"Transaction **#{new_id}** saved to **{ctx['profile_name']}** as a user-entered record.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not save transaction: {exc}")

# ---------------------------------------------------------------------------
# TAB 3: EDIT / DELETE
# ---------------------------------------------------------------------------
with tab_edit:
    all_tx = database.get_transactions(ctx["profile_id"], source_filter=ctx["source_filter"])
    if all_tx.empty:
        st.info("No transactions available to edit or delete.")
    else:
        options_map = {
            f"#{int(r['transaction_id'])} | {r['date']} | {r['description']} ({format_currency(float(r['amount']))})": int(r["transaction_id"])
            for _, r in all_tx.iterrows()
        }
        selected_label = st.selectbox("Select Transaction to Modify", list(options_map.keys()))
        selected_id = options_map[selected_label]
        row = all_tx[all_tx["transaction_id"] == selected_id].iloc[0]

        with st.form("edit_transaction_form"):
            e1, e2, e3 = st.columns(3)
            with e1:
                e_date = st.date_input("Date", value=date.fromisoformat(str(row["date"])))
                e_amount = st.number_input(f"Amount ({config.CURRENCY_SYMBOL})", min_value=0.01, value=float(row["amount"]), step=10.0, format="%.2f")
            with e2:
                e_type = st.selectbox("Transaction Type", ["Expense", "Income"], index=0 if row["transaction_type"] == "Expense" else 1)
                e_cat = st.text_input("Category", value=str(row["category"]))
            with e3:
                pay_opts = list(config.VALID_PAYMENT_METHODS)
                pay_idx = pay_opts.index(row["payment_method"]) if row["payment_method"] in pay_opts else 0
                e_pay = st.selectbox("Payment Method", pay_opts, index=pay_idx)
                st.text_input("Source", value="Synthetic Sample" if int(row["is_sample"]) == 1 else "User-Entered / Imported", disabled=True)

            e_desc = st.text_input("Description", value=str(row["description"]))
            e_notes = st.text_area("Notes", value=str(row["notes"] or ""))

            b_save, b_del = st.columns(2)
            with b_save:
                save_btn = st.form_submit_button("Update Transaction", type="primary", width="stretch")
            with b_del:
                del_btn = st.form_submit_button("🗑️ Delete Transaction", width="stretch")

            if save_btn:
                try:
                    updated = database.update_transaction(
                        transaction_id=selected_id,
                        profile_id=ctx["profile_id"],
                        date_str=e_date.isoformat(),
                        description=e_desc,
                        category=e_cat,
                        amount=e_amount,
                        transaction_type=e_type,
                        payment_method=e_pay,
                        notes=e_notes,
                    )
                    if updated:
                        st.success(f"Updated transaction #{selected_id}.")
                        st.rerun()
                    else:
                        st.error("Transaction could not be updated.")
                except Exception as exc:
                    st.error(f"Update failed: {exc}")

            if del_btn:
                if database.delete_transaction(selected_id, ctx["profile_id"]):
                    st.warning(f"Deleted transaction #{selected_id}.")
                    st.rerun()
                else:
                    st.error("Transaction not found in the active profile.")

# ---------------------------------------------------------------------------
# TAB 4: EXPORT
# ---------------------------------------------------------------------------
with tab_export:
    export_df = database.get_transactions(ctx["profile_id"], source_filter=ctx["source_filter"])
    budgets_df = database.get_budgets(ctx["profile_id"])
    slug = ctx["profile_name"].lower().replace(" ", "_")

    if export_df.empty:
        st.info("No data to export yet.")
    else:
        col_a, col_b = st.columns(2)
        with col_a:
            st.download_button(
                "⬇️ Download Transactions (CSV)",
                data=excel_handler.dataframe_to_csv_bytes(export_df),
                file_name=f"spendwise_{slug}_transactions.csv",
                mime="text/csv",
                width="stretch",
            )
        with col_b:
            xlsx_bytes = excel_handler.build_excel_report_bytes(export_df, budgets_df, ctx["profile_name"])
            st.download_button(
                "⬇️ Download Full Workbook (Excel .xlsx)",
                data=xlsx_bytes,
                file_name=f"spendwise_{slug}_workbook.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
            )
        st.caption("The Excel workbook includes 5 styled sheets: Transactions, Monthly Summary, Category Summary, Budget Performance, and Data Quality Report.")
