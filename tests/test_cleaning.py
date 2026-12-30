"""Tests for Pandas data cleaning, validation, normalization & duplicate handling."""

import pandas as pd
import pytest

from src import data_cleaning


def test_clean_handles_missing_invalid_duplicates_and_synonyms():
    raw = pd.DataFrame([
        # Valid row with messy case, currency symbol, synonyms & DD/MM/YYYY date
        {"date": "15/01/2026", "description": "  swiggy lunch ", "category": "swiggy", "amount": "₹350.50", "transaction_type": "expense", "payment_method": "gpay"},
        # Exact duplicate of above
        {"date": "15/01/2026", "description": "  swiggy lunch ", "category": "swiggy", "amount": "₹350.50", "transaction_type": "expense", "payment_method": "gpay"},
        # Missing description -> rejected
        {"date": "2026-01-16", "description": "", "category": "Food", "amount": "120", "transaction_type": "Expense", "payment_method": "UPI"},
        # Invalid date -> rejected
        {"date": "not-a-date", "description": "Bad Date", "category": "Food", "amount": "200", "transaction_type": "Expense", "payment_method": "Cash"},
        # Negative amount -> rejected
        {"date": "2026-01-18", "description": "Negative Mistake", "category": "Shopping", "amount": "-500", "transaction_type": "Expense", "payment_method": "UPI"},
        # Zero amount -> rejected
        {"date": "2026-01-19", "description": "Zero Amount", "category": "Food", "amount": "0", "transaction_type": "Expense", "payment_method": "Cash"},
        # Non-numeric amount -> rejected
        {"date": "2026-01-20", "description": "Alpha Amount", "category": "Travel", "amount": "abc", "transaction_type": "Expense", "payment_method": "UPI"},
        # Invalid transaction_type -> rejected
        {"date": "2026-01-21", "description": "Bad Type", "category": "Food", "amount": "100", "transaction_type": "Refund", "payment_method": "UPI"},
        # Missing category & payment -> filled with defaults
        {"date": "2026-01-22", "description": "Campus Book", "category": "", "amount": "499", "transaction_type": "Expense", "payment_method": ""},
    ])
    raw_copy = raw.copy()

    cleaned, rejected, report = data_cleaning.clean_transactions_dataframe(raw, default_financial_stage="Student")

    # Original raw DataFrame must remain untouched
    pd.testing.assert_frame_equal(raw, raw_copy)

    assert len(cleaned) == 2
    assert report["rows_before"] == 9
    assert report["rows_after"] == 2
    assert report["duplicates_removed"] == 1
    assert report["invalid_rows_removed"] == 6
    assert report["invalid_dates"] == 1
    assert report["negative_or_zero_amounts"] == 2
    assert report["invalid_amounts"] == 1
    assert report["invalid_transaction_types"] == 1
    assert report["missing_descriptions"] == 1

    # Check normalization outputs
    first = cleaned.iloc[0]
    assert first["date"] == "2026-01-15"
    assert first["category"] == "Food"
    assert first["payment_method"] == "UPI"
    assert first["transaction_type"] == "Expense"
    assert first["amount"] == pytest.approx(350.50)

    second = cleaned.iloc[1]
    assert second["category"] == "Uncategorized"
    assert second["payment_method"] == "UPI"
    assert len(rejected) == 7  # 6 invalid + 1 duplicate


def test_clean_raises_on_missing_required_columns():
    df = pd.DataFrame([{"foo": 1, "bar": 2}])
    with pytest.raises(ValueError, match="missing required column"):
        data_cleaning.clean_transactions_dataframe(df)


def test_clean_handles_empty_dataframe():
    cleaned, rejected, report = data_cleaning.clean_transactions_dataframe(pd.DataFrame())
    assert cleaned.empty
    assert rejected.empty
    assert report["rows_before"] == 0
    assert report["rows_after"] == 0
