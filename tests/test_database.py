"""Integration tests for SQLite schema, multi-profile isolation, CRUD, and SQL queries."""

import re

import pytest

import config
from src import database, sample_data


def test_default_profiles_seeded(temp_db):
    profiles = database.get_profiles(db_path=temp_db)
    names = set(profiles["profile_name"].tolist())
    assert {"Student", "Working Professional"}.issubset(names)


def test_strict_profile_isolation(temp_db):
    student = database.get_profile_by_name("Student", db_path=temp_db)
    work = database.get_profile_by_name("Working Professional", db_path=temp_db)

    s_id = database.add_transaction(
        profile_id=student["profile_id"],
        date_str="2026-05-01",
        description="Canteen Lunch",
        category="Food",
        amount=120.0,
        transaction_type="Expense",
        payment_method="UPI",
        db_path=temp_db,
    )
    w_id = database.add_transaction(
        profile_id=work["profile_id"],
        date_str="2026-05-01",
        description="Office Salary",
        category="Salary",
        amount=65000.0,
        transaction_type="Income",
        payment_method="Bank Transfer",
        db_path=temp_db,
    )

    s_tx = database.get_transactions(student["profile_id"], db_path=temp_db)
    w_tx = database.get_transactions(work["profile_id"], db_path=temp_db)

    assert len(s_tx) == 1 and s_tx.iloc[0]["transaction_id"] == s_id
    assert len(w_tx) == 1 and w_tx.iloc[0]["transaction_id"] == w_id

    # Cross-profile delete must NOT affect another profile's row
    assert not database.delete_transaction(w_id, student["profile_id"], db_path=temp_db)
    assert len(database.get_transactions(work["profile_id"], db_path=temp_db)) == 1


def test_sample_vs_user_source_filtering(temp_db):
    student = database.get_profile_by_name("Student", db_path=temp_db)
    database.add_transaction(
        profile_id=student["profile_id"], date_str="2026-05-02", description="Demo Row",
        category="Food", amount=100, transaction_type="Expense", is_sample=1, data_source="synthetic_sample", db_path=temp_db,
    )
    database.add_transaction(
        profile_id=student["profile_id"], date_str="2026-05-03", description="Real Row",
        category="Food", amount=250, transaction_type="Expense", is_sample=0, data_source="manual", db_path=temp_db,
    )

    assert len(database.get_transactions(student["profile_id"], source_filter="sample", db_path=temp_db)) == 1
    assert len(database.get_transactions(student["profile_id"], source_filter="user", db_path=temp_db)) == 1
    assert len(database.get_transactions(student["profile_id"], source_filter="all", db_path=temp_db)) == 2

    # Clearing sample records must keep user records intact
    removed = database.clear_sample_transactions(student["profile_id"], db_path=temp_db)
    assert removed == 1
    remaining = database.get_transactions(student["profile_id"], source_filter="all", db_path=temp_db)
    assert len(remaining) == 1 and remaining.iloc[0]["description"] == "Real Row"


def test_transaction_validation_rejects_bad_inputs(temp_db):
    student = database.get_profile_by_name("Student", db_path=temp_db)
    with pytest.raises(ValueError, match="greater than zero"):
        database.add_transaction(student["profile_id"], "2026-05-01", "Bad", "Food", -50, "Expense", db_path=temp_db)
    with pytest.raises(ValueError, match="Invalid transaction_type"):
        database.add_transaction(student["profile_id"], "2026-05-01", "Bad", "Food", 50, "Swap", db_path=temp_db)
    with pytest.raises(ValueError, match="Invalid transaction date"):
        database.add_transaction(student["profile_id"], "99-99-9999", "Bad", "Food", 50, "Expense", db_path=temp_db)


def test_budget_upsert_and_delete(temp_db):
    student = database.get_profile_by_name("Student", db_path=temp_db)
    b1 = database.upsert_budget(student["profile_id"], "Food", "2026-06", 2000.0, db_path=temp_db)
    b2 = database.upsert_budget(student["profile_id"], "Food", "2026-06", 2500.0, db_path=temp_db)
    assert b1 == b2
    df = database.get_budgets(student["profile_id"], month="2026-06", db_path=temp_db)
    assert len(df) == 1 and df.iloc[0]["monthly_budget"] == pytest.approx(2500.0)
    assert database.delete_budget(b1, student["profile_id"], db_path=temp_db)


def test_sql_console_blocks_mutations(temp_db):
    with pytest.raises(ValueError, match="read-only|blocked"):
        database.run_select_query("DELETE FROM transactions;", db_path=temp_db)
    with pytest.raises(ValueError, match="read-only|blocked"):
        database.run_select_query("DROP TABLE profiles;", db_path=temp_db)


def test_all_17_analytical_sql_queries_execute(temp_db):
    counts = sample_data.seed_database_with_sample_data(db_path=temp_db, force_reload=True)
    assert counts["student"] + counts["professional"] >= 500

    content = config.ANALYSIS_SQL_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        r"--\s*@query:\s*(?P<title>[^|\n]+)\|\s*(?P<scope>[^|\n]+)\|\s*(?P<desc>[^\n]+)\n(?P<sql>.*?)(?=--\s*@query:|\Z)",
        re.DOTALL,
    )
    matches = list(pattern.finditer(content))
    assert len(matches) >= 15

    student = database.get_profile_by_name("Student", db_path=temp_db)
    for m in matches:
        sql = m.group("sql").strip().replace(":profile_id", str(student["profile_id"]))
        res = database.run_select_query(sql, db_path=temp_db)
        assert res is not None
        assert len(res) >= 1, f"Query '{m.group('title')}' unexpectedly returned 0 rows"
