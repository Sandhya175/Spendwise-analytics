"""Shared pytest fixtures providing isolated temporary SQLite databases."""

from pathlib import Path
import sys

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import database


@pytest.fixture
def temp_db(tmp_path: Path) -> Path:
    """Create a fresh initialized SQLite database per test."""
    db_file = tmp_path / "test_spendwise.db"
    database.init_db(db_path=db_file, seed_defaults=True)
    return db_file


@pytest.fixture
def sample_transactions_df() -> pd.DataFrame:
    """Deterministic multi-month transactions for analytical calculation tests."""
    return pd.DataFrame([
        # Jan 2026
        {"transaction_id": 1, "date": "2026-01-01", "description": "Monthly Salary", "category": "Salary", "amount": 50000.0, "transaction_type": "Income", "payment_method": "Bank Transfer", "financial_stage": "Working Professional", "spending_class": "Income", "is_sample": 1},
        {"transaction_id": 2, "date": "2026-01-03", "description": "Apartment Rent", "category": "Rent", "amount": 15000.0, "transaction_type": "Expense", "payment_method": "Bank Transfer", "financial_stage": "Working Professional", "spending_class": "Essential", "is_sample": 1},
        {"transaction_id": 3, "date": "2026-01-10", "description": "Weekend Dinner", "category": "Food", "amount": 2000.0, "transaction_type": "Expense", "payment_method": "UPI", "financial_stage": "Working Professional", "spending_class": "Essential", "is_sample": 1},
        {"transaction_id": 4, "date": "2026-01-12", "description": "Netflix Bundle", "category": "Subscriptions", "amount": 500.0, "transaction_type": "Expense", "payment_method": "Credit Card", "financial_stage": "Working Professional", "spending_class": "Discretionary", "is_sample": 1},
        {"transaction_id": 5, "date": "2026-01-15", "description": "Mutual Fund SIP", "category": "Savings", "amount": 10000.0, "transaction_type": "Expense", "payment_method": "Bank Transfer", "financial_stage": "Working Professional", "spending_class": "Savings", "is_sample": 1},
        # Feb 2026
        {"transaction_id": 6, "date": "2026-02-01", "description": "Monthly Salary", "category": "Salary", "amount": 50000.0, "transaction_type": "Income", "payment_method": "Bank Transfer", "financial_stage": "Working Professional", "spending_class": "Income", "is_sample": 1},
        {"transaction_id": 7, "date": "2026-02-03", "description": "Apartment Rent", "category": "Rent", "amount": 15000.0, "transaction_type": "Expense", "payment_method": "Bank Transfer", "financial_stage": "Working Professional", "spending_class": "Essential", "is_sample": 1},
        {"transaction_id": 8, "date": "2026-02-12", "description": "Netflix Bundle", "category": "Subscriptions", "amount": 500.0, "transaction_type": "Expense", "payment_method": "Credit Card", "financial_stage": "Working Professional", "spending_class": "Discretionary", "is_sample": 1},
        {"transaction_id": 9, "date": "2026-02-14", "description": "Gadget Purchase", "category": "Shopping", "amount": 4500.0, "transaction_type": "Expense", "payment_method": "Credit Card", "financial_stage": "Working Professional", "spending_class": "Discretionary", "is_sample": 1},
        {"transaction_id": 10, "date": "2026-02-15", "description": "Mutual Fund SIP", "category": "Savings", "amount": 10000.0, "transaction_type": "Expense", "payment_method": "Bank Transfer", "financial_stage": "Working Professional", "spending_class": "Savings", "is_sample": 1},
    ])
