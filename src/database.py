"""
SQLite Database Layer for SpendWise Analytics.

Handles connection lifecycle (with foreign keys enabled), schema creation,
default profile/category seeding, and strict profile-scoped CRUD operations
for profiles, transactions, budgets, categories, and import audit logs.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator, Iterable, Optional

import pandas as pd

import config


# ---------------------------------------------------------------------------
# Connection & Schema Initialization
# ---------------------------------------------------------------------------
@contextmanager
def get_connection(db_path: Path | str = config.DB_PATH) -> Generator[sqlite3.Connection, None, None]:
    """Yield a SQLite connection with foreign keys enforced and Row factory enabled."""
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_file), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | str = config.DB_PATH, seed_defaults: bool = True) -> None:
    """Create database tables from `sql/schema.sql` and optionally seed defaults."""
    schema_sql = config.SCHEMA_SQL_PATH.read_text(encoding="utf-8")
    with get_connection(db_path) as conn:
        conn.executescript(schema_sql)
        if seed_defaults:
            _seed_profiles(conn)
            _seed_categories(conn)


def _seed_profiles(conn: sqlite3.Connection) -> None:
    """Insert default independent profiles (Student & Working Professional) if missing."""
    for prof in config.DEFAULT_PROFILES:
        conn.execute(
            """
            INSERT OR IGNORE INTO profiles
                (profile_name, financial_stage, currency, description, is_default)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                prof["profile_name"],
                prof["financial_stage"],
                prof["currency"],
                prof["description"],
                prof["is_default"],
            ),
        )


def _seed_categories(conn: sqlite3.Connection) -> None:
    """Insert canonical Income and Expense categories if missing."""
    for name, ctype, sclass, stage, desc in config.DEFAULT_CATEGORIES:
        conn.execute(
            """
            INSERT OR IGNORE INTO categories
                (category_name, category_type, spending_class, financial_stage, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            (name, ctype, sclass, stage, desc),
        )


# ---------------------------------------------------------------------------
# Profile Management (Extensible beyond Student & Working Professional)
# ---------------------------------------------------------------------------
def get_profiles(db_path: Path | str = config.DB_PATH) -> pd.DataFrame:
    """Return all financial profiles ordered by default status and id."""
    with get_connection(db_path) as conn:
        return pd.read_sql_query(
            "SELECT * FROM profiles ORDER BY is_default DESC, profile_id ASC",
            conn,
        )


def get_profile_by_id(profile_id: int, db_path: Path | str = config.DB_PATH) -> Optional[dict[str, Any]]:
    """Fetch a single profile record by profile_id."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM profiles WHERE profile_id = ?",
            (int(profile_id),),
        ).fetchone()
        return dict(row) if row else None


def get_profile_by_name(profile_name: str, db_path: Path | str = config.DB_PATH) -> Optional[dict[str, Any]]:
    """Fetch a single profile record by unique profile_name."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM profiles WHERE profile_name = ?",
            (profile_name.strip(),),
        ).fetchone()
        return dict(row) if row else None


def create_profile(
    profile_name: str,
    financial_stage: str = "Other",
    description: str = "",
    currency: str = config.CURRENCY_CODE,
    db_path: Path | str = config.DB_PATH,
) -> int:
    """Create a new independent financial profile and return its profile_id."""
    clean_name = (profile_name or "").strip()
    if not clean_name:
        raise ValueError("Profile name cannot be empty.")
    if financial_stage not in config.VALID_FINANCIAL_STAGES:
        raise ValueError(f"Invalid financial stage. Choose from {config.VALID_FINANCIAL_STAGES}.")

    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO profiles (profile_name, financial_stage, currency, description, is_default)
            VALUES (?, ?, ?, ?, 0)
            """,
            (clean_name, financial_stage, currency, (description or "").strip()),
        )
        return int(cur.lastrowid)


# ---------------------------------------------------------------------------
# Categories Lookup
# ---------------------------------------------------------------------------
def get_categories(
    transaction_type: Optional[str] = None,
    financial_stage: Optional[str] = None,
    db_path: Path | str = config.DB_PATH,
) -> pd.DataFrame:
    """Return canonical categories optionally filtered by type and financial stage."""
    clauses: list[str] = []
    params: list[Any] = []
    if transaction_type:
        clauses.append("category_type = ?")
        params.append(transaction_type)
    if financial_stage and financial_stage != "Other":
        clauses.append("(financial_stage = ? OR financial_stage = 'Both')")
        params.append(financial_stage)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"SELECT * FROM categories {where_sql} ORDER BY category_type DESC, category_name ASC"
    with get_connection(db_path) as conn:
        return pd.read_sql_query(query, conn, params=params)


def resolve_category_id(
    conn: sqlite3.Connection,
    category_name: str,
    transaction_type: str,
    financial_stage: str = "Both",
) -> int:
    """Find an existing category_id or create a custom category entry cleanly."""
    clean_name = category_name.strip()
    row = conn.execute(
        "SELECT category_id FROM categories WHERE lower(category_name) = lower(?) AND category_type = ?",
        (clean_name, transaction_type),
    ).fetchone()
    if row:
        return int(row["category_id"])

    # Assign default spending class for custom user-supplied categories
    spending_class = (
        "Income"
        if transaction_type == "Income"
        else config.CATEGORY_CLASS_MAP.get(clean_name, "Discretionary")
    )
    stage_val = financial_stage if financial_stage in ("Student", "Working Professional", "Both") else "Both"
    cur = conn.execute(
        """
        INSERT INTO categories (category_name, category_type, spending_class, financial_stage, description)
        VALUES (?, ?, ?, ?, 'User-added category')
        """,
        (clean_name, transaction_type, spending_class, stage_val),
    )
    return int(cur.lastrowid)


# ---------------------------------------------------------------------------
# Transaction CRUD (Strictly Scoped by `profile_id`)
# ---------------------------------------------------------------------------
def _validate_transaction_inputs(
    date_str: str,
    description: str,
    category: str,
    amount: float,
    transaction_type: str,
    payment_method: str,
    data_source: str,
) -> tuple[str, str, str, float, str, str, str]:
    """Validate and normalize scalar transaction fields before database write."""
    parsed_date = pd.to_datetime(date_str, errors="coerce")
    if pd.isna(parsed_date):
        raise ValueError(f"Invalid transaction date: '{date_str}'. Use YYYY-MM-DD format.")
    iso_date = parsed_date.strftime("%Y-%m-%d")

    clean_desc = (description or "").strip()
    if not clean_desc:
        raise ValueError("Transaction description cannot be empty.")

    clean_cat = (category or "").strip()
    if not clean_cat:
        raise ValueError("Transaction category cannot be empty.")

    try:
        numeric_amount = round(float(amount), 2)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Amount must be a valid number, got '{amount}'.") from exc
    if numeric_amount <= 0:
        raise ValueError("Transaction amount must be strictly greater than zero.")

    if transaction_type not in config.VALID_TRANSACTION_TYPES:
        raise ValueError(
            f"Invalid transaction_type '{transaction_type}'. Must be one of {config.VALID_TRANSACTION_TYPES}."
        )

    clean_payment = (payment_method or "UPI").strip()
    if data_source not in config.VALID_DATA_SOURCES:
        raise ValueError(f"Invalid data_source '{data_source}'.")

    return iso_date, clean_desc, clean_cat, numeric_amount, transaction_type, clean_payment, data_source


def add_transaction(
    profile_id: int,
    date_str: str,
    description: str,
    category: str,
    amount: float,
    transaction_type: str,
    payment_method: str = "UPI",
    financial_stage: Optional[str] = None,
    notes: str = "",
    is_sample: int = 0,
    data_source: str = "manual",
    import_batch_id: Optional[str] = None,
    db_path: Path | str = config.DB_PATH,
) -> int:
    """Insert a single validated transaction belonging to `profile_id`."""
    (
        iso_date,
        clean_desc,
        clean_cat,
        numeric_amount,
        txn_type,
        clean_payment,
        clean_source,
    ) = _validate_transaction_inputs(
        date_str, description, category, amount, transaction_type, payment_method, data_source
    )

    with get_connection(db_path) as conn:
        prof = conn.execute(
            "SELECT financial_stage FROM profiles WHERE profile_id = ?",
            (int(profile_id),),
        ).fetchone()
        if not prof:
            raise ValueError(f"Profile ID {profile_id} does not exist.")
        stage = financial_stage or prof["financial_stage"]
        category_id = resolve_category_id(conn, clean_cat, txn_type, stage)

        cur = conn.execute(
            """
            INSERT INTO transactions (
                profile_id, category_id, date, description, category, amount,
                transaction_type, payment_method, financial_stage, notes,
                is_sample, data_source, import_batch_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(profile_id),
                category_id,
                iso_date,
                clean_desc,
                clean_cat,
                numeric_amount,
                txn_type,
                clean_payment,
                stage,
                (notes or "").strip(),
                1 if is_sample else 0,
                clean_source,
                import_batch_id,
            ),
        )
        return int(cur.lastrowid)


def bulk_insert_transactions(
    profile_id: int,
    df: pd.DataFrame,
    is_sample: int = 0,
    data_source: str = "csv_import",
    import_batch_id: Optional[str] = None,
    db_path: Path | str = config.DB_PATH,
) -> int:
    """Bulk-insert cleaned transactions for a single profile in one atomic transaction."""
    if df.empty:
        return 0

    required_cols = {"date", "description", "category", "amount", "transaction_type"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns for bulk insert: {sorted(missing)}")

    with get_connection(db_path) as conn:
        prof = conn.execute(
            "SELECT financial_stage FROM profiles WHERE profile_id = ?",
            (int(profile_id),),
        ).fetchone()
        if not prof:
            raise ValueError(f"Profile ID {profile_id} does not exist.")
        default_stage = prof["financial_stage"]

        # Cache category IDs to keep bulk inserts fast
        cat_cache: dict[tuple[str, str], int] = {}
        rows_to_insert: list[tuple[Any, ...]] = []

        for row in df.to_dict(orient="records"):
            iso_date, clean_desc, clean_cat, amt, txn_type, pay_method, clean_src = (
                _validate_transaction_inputs(
                    str(row["date"]),
                    str(row["description"]),
                    str(row["category"]),
                    row["amount"],
                    str(row["transaction_type"]),
                    str(row.get("payment_method") or "UPI"),
                    str(row.get("data_source") or data_source),
                )
            )
            stage = str(row.get("financial_stage") or default_stage).strip() or default_stage
            notes = str(row.get("notes") or "").strip()
            sample_flag = int(row.get("is_sample", is_sample))
            cache_key = (clean_cat.lower(), txn_type)
            if cache_key not in cat_cache:
                cat_cache[cache_key] = resolve_category_id(conn, clean_cat, txn_type, stage)

            rows_to_insert.append(
                (
                    int(profile_id),
                    cat_cache[cache_key],
                    iso_date,
                    clean_desc,
                    clean_cat,
                    amt,
                    txn_type,
                    pay_method,
                    stage,
                    notes,
                    1 if sample_flag else 0,
                    clean_src,
                    import_batch_id,
                )
            )

        conn.executemany(
            """
            INSERT INTO transactions (
                profile_id, category_id, date, description, category, amount,
                transaction_type, payment_method, financial_stage, notes,
                is_sample, data_source, import_batch_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows_to_insert,
        )
        return len(rows_to_insert)


def get_transactions(
    profile_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    categories: Optional[Iterable[str]] = None,
    transaction_type: Optional[str] = None,
    source_filter: str = "all",
    search_text: Optional[str] = None,
    db_path: Path | str = config.DB_PATH,
) -> pd.DataFrame:
    """
    Fetch transactions strictly scoped to `profile_id`, joined with category metadata.

    source_filter:
      - 'all': both synthetic sample and user-entered/imported records
      - 'sample': synthetic sample records only (is_sample = 1)
      - 'user': user-entered or imported records only (is_sample = 0)
    """
    clauses = ["t.profile_id = ?"]
    params: list[Any] = [int(profile_id)]

    if start_date:
        clauses.append("t.date >= ?")
        params.append(str(start_date))
    if end_date:
        clauses.append("t.date <= ?")
        params.append(str(end_date))
    if categories:
        cat_list = [c for c in categories if c]
        if cat_list:
            placeholders = ",".join(["?"] * len(cat_list))
            clauses.append(f"t.category IN ({placeholders})")
            params.extend(cat_list)
    if transaction_type in config.VALID_TRANSACTION_TYPES:
        clauses.append("t.transaction_type = ?")
        params.append(transaction_type)
    if source_filter == "sample":
        clauses.append("t.is_sample = 1")
    elif source_filter == "user":
        clauses.append("t.is_sample = 0")
    if search_text and search_text.strip():
        like_term = f"%{search_text.strip()}%"
        clauses.append("(t.description LIKE ? OR t.notes LIKE ? OR t.category LIKE ?)")
        params.extend([like_term, like_term, like_term])

    where_sql = " AND ".join(clauses)
    query = f"""
        SELECT
            t.transaction_id,
            t.profile_id,
            p.profile_name,
            t.date,
            t.description,
            t.category,
            COALESCE(c.spending_class, CASE WHEN t.transaction_type = 'Income' THEN 'Income' ELSE 'Discretionary' END) AS spending_class,
            t.amount,
            t.transaction_type,
            t.payment_method,
            t.financial_stage,
            t.notes,
            t.is_sample,
            t.data_source,
            t.import_batch_id,
            t.created_at,
            t.updated_at
        FROM transactions t
        JOIN profiles p ON t.profile_id = p.profile_id
        LEFT JOIN categories c ON t.category_id = c.category_id
        WHERE {where_sql}
        ORDER BY t.date DESC, t.transaction_id DESC
    """
    with get_connection(db_path) as conn:
        return pd.read_sql_query(query, conn, params=params)


def get_profile_record_counts(profile_id: int, db_path: Path | str = config.DB_PATH) -> dict[str, int]:
    """Return total, sample, and user-entered transaction counts for a profile."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(CASE WHEN is_sample = 1 THEN 1 ELSE 0 END), 0) AS sample_count,
                COALESCE(SUM(CASE WHEN is_sample = 0 THEN 1 ELSE 0 END), 0) AS user_count
            FROM transactions
            WHERE profile_id = ?
            """,
            (int(profile_id),),
        ).fetchone()
        return {
            "total": int(row["total"]),
            "sample": int(row["sample_count"]),
            "user": int(row["user_count"]),
        }


def update_transaction(
    transaction_id: int,
    profile_id: int,
    date_str: str,
    description: str,
    category: str,
    amount: float,
    transaction_type: str,
    payment_method: str,
    notes: str = "",
    db_path: Path | str = config.DB_PATH,
) -> bool:
    """Update a transaction ensuring it belongs to the specified `profile_id`."""
    iso_date, clean_desc, clean_cat, amt, txn_type, pay_method, _ = _validate_transaction_inputs(
        date_str, description, category, amount, transaction_type, payment_method, "manual"
    )

    with get_connection(db_path) as conn:
        prof = conn.execute(
            "SELECT financial_stage FROM profiles WHERE profile_id = ?",
            (int(profile_id),),
        ).fetchone()
        if not prof:
            raise ValueError(f"Profile ID {profile_id} does not exist.")
        category_id = resolve_category_id(conn, clean_cat, txn_type, prof["financial_stage"])

        cur = conn.execute(
            """
            UPDATE transactions
            SET category_id = ?,
                date = ?,
                description = ?,
                category = ?,
                amount = ?,
                transaction_type = ?,
                payment_method = ?,
                notes = ?,
                updated_at = datetime('now')
            WHERE transaction_id = ? AND profile_id = ?
            """,
            (
                category_id,
                iso_date,
                clean_desc,
                clean_cat,
                amt,
                txn_type,
                pay_method,
                (notes or "").strip(),
                int(transaction_id),
                int(profile_id),
            ),
        )
        return cur.rowcount > 0


def delete_transaction(
    transaction_id: int,
    profile_id: int,
    db_path: Path | str = config.DB_PATH,
) -> bool:
    """Delete a single transaction strictly scoped to `profile_id`."""
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM transactions WHERE transaction_id = ? AND profile_id = ?",
            (int(transaction_id), int(profile_id)),
        )
        return cur.rowcount > 0


def clear_sample_transactions(
    profile_id: Optional[int] = None,
    db_path: Path | str = config.DB_PATH,
) -> int:
    """Remove synthetic sample records (optionally for a single profile) without touching user data."""
    with get_connection(db_path) as conn:
        if profile_id is not None:
            cur = conn.execute(
                "DELETE FROM transactions WHERE profile_id = ? AND is_sample = 1",
                (int(profile_id),),
            )
            conn.execute(
                "DELETE FROM budgets WHERE profile_id = ? AND is_sample = 1",
                (int(profile_id),),
            )
        else:
            cur = conn.execute("DELETE FROM transactions WHERE is_sample = 1")
            conn.execute("DELETE FROM budgets WHERE is_sample = 1")
        return cur.rowcount


# ---------------------------------------------------------------------------
# Budget CRUD (Strictly Scoped by `profile_id`)
# ---------------------------------------------------------------------------
def upsert_budget(
    profile_id: int,
    category: str,
    month: str,
    monthly_budget: float,
    notes: str = "",
    is_sample: int = 0,
    db_path: Path | str = config.DB_PATH,
) -> int:
    """Create or update a monthly category budget for `profile_id`."""
    clean_cat = (category or "").strip()
    if not clean_cat:
        raise ValueError("Budget category cannot be empty.")

    parsed_month = pd.to_datetime(f"{month}-01" if len(str(month).strip()) == 7 else str(month), errors="coerce")
    if pd.isna(parsed_month):
        raise ValueError(f"Invalid month '{month}'. Use YYYY-MM format.")
    iso_month = parsed_month.strftime("%Y-%m")

    try:
        amount = round(float(monthly_budget), 2)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Monthly budget must be a valid number, got '{monthly_budget}'.") from exc
    if amount <= 0:
        raise ValueError("Monthly budget must be strictly greater than zero.")

    with get_connection(db_path) as conn:
        prof = conn.execute(
            "SELECT financial_stage FROM profiles WHERE profile_id = ?",
            (int(profile_id),),
        ).fetchone()
        if not prof:
            raise ValueError(f"Profile ID {profile_id} does not exist.")
        category_id = resolve_category_id(conn, clean_cat, "Expense", prof["financial_stage"])

        conn.execute(
            """
            INSERT INTO budgets (profile_id, category_id, category, month, monthly_budget, notes, is_sample)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(profile_id, category, month) DO UPDATE SET
                monthly_budget = excluded.monthly_budget,
                category_id = excluded.category_id,
                notes = excluded.notes,
                is_sample = excluded.is_sample,
                updated_at = datetime('now')
            """,
            (
                int(profile_id),
                category_id,
                clean_cat,
                iso_month,
                amount,
                (notes or "").strip(),
                1 if is_sample else 0,
            ),
        )
        row = conn.execute(
            "SELECT budget_id FROM budgets WHERE profile_id = ? AND category = ? AND month = ?",
            (int(profile_id), clean_cat, iso_month),
        ).fetchone()
        return int(row["budget_id"])


def get_budgets(
    profile_id: int,
    month: Optional[str] = None,
    db_path: Path | str = config.DB_PATH,
) -> pd.DataFrame:
    """Fetch planned budgets strictly scoped to `profile_id`."""
    clauses = ["b.profile_id = ?"]
    params: list[Any] = [int(profile_id)]
    if month:
        clauses.append("b.month = ?")
        params.append(month)
    where_sql = " AND ".join(clauses)
    query = f"""
        SELECT
            b.budget_id,
            b.profile_id,
            b.category,
            b.month,
            b.monthly_budget,
            b.notes,
            b.is_sample,
            b.updated_at
        FROM budgets b
        WHERE {where_sql}
        ORDER BY b.month DESC, b.category ASC
    """
    with get_connection(db_path) as conn:
        return pd.read_sql_query(query, conn, params=params)


def delete_budget(
    budget_id: int,
    profile_id: int,
    db_path: Path | str = config.DB_PATH,
) -> bool:
    """Delete a budget entry belonging to `profile_id`."""
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM budgets WHERE budget_id = ? AND profile_id = ?",
            (int(budget_id), int(profile_id)),
        )
        return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Import Audit Logs
# ---------------------------------------------------------------------------
def record_import_log(
    batch_id: str,
    profile_id: int,
    original_filename: str,
    raw_file_path: str,
    processed_file_path: Optional[str],
    summary: dict[str, Any],
    db_path: Path | str = config.DB_PATH,
) -> None:
    """Persist metadata and before/after quality metrics for an imported file."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO import_logs (
                batch_id, profile_id, original_filename, raw_file_path,
                processed_file_path, rows_raw, rows_clean, rows_dropped,
                duplicates_removed, missing_values_handled
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                batch_id,
                int(profile_id),
                original_filename,
                str(raw_file_path),
                str(processed_file_path) if processed_file_path else None,
                int(summary.get("rows_before", 0)),
                int(summary.get("rows_after", 0)),
                int(summary.get("invalid_rows_removed", 0)),
                int(summary.get("duplicates_removed", 0)),
                int(summary.get("missing_values_handled", 0)),
            ),
        )


def get_import_logs(profile_id: int, db_path: Path | str = config.DB_PATH) -> pd.DataFrame:
    """Return import audit history for a specific profile."""
    with get_connection(db_path) as conn:
        return pd.read_sql_query(
            """
            SELECT batch_id, original_filename, rows_raw, rows_clean,
                   rows_dropped, duplicates_removed, missing_values_handled, imported_at
            FROM import_logs
            WHERE profile_id = ?
            ORDER BY imported_at DESC
            """,
            conn,
            params=[int(profile_id)],
        )


# ---------------------------------------------------------------------------
# Safe Read-Only SQL Runner for Analytics Page
# ---------------------------------------------------------------------------
def run_select_query(
    sql: str,
    params: Optional[Iterable[Any]] = None,
    db_path: Path | str = config.DB_PATH,
) -> pd.DataFrame:
    """Execute a read-only SELECT/WITH SQL query and return the result as a DataFrame."""
    stripped = (sql or "").strip().lstrip(";")
    if not stripped:
        raise ValueError("SQL query cannot be empty.")

    # Disallow stacked mutating statements and ignore leading SQL comment lines
    cleaned_no_comments = "\n".join(
        line for line in stripped.splitlines() if not line.strip().startswith("--")
    ).strip()
    if not cleaned_no_comments:
        raise ValueError("SQL query contains no executable statement.")

    first_token = cleaned_no_comments.split(None, 1)[0].upper()
    if first_token not in ("SELECT", "WITH", "PRAGMA", "EXPLAIN"):
        raise ValueError("Only read-only SELECT / WITH analytical queries are allowed here.")

    forbidden = ("DROP ", "DELETE ", "UPDATE ", "INSERT ", "ALTER ", "TRUNCATE ", "ATTACH ", "DETACH ")
    upper_sql = f" {cleaned_no_comments.upper()} "
    if any(keyword in upper_sql for keyword in forbidden):
        raise ValueError("Data-modifying SQL statements are blocked in the SQL Analytics console.")

    with get_connection(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=list(params) if params else None)
