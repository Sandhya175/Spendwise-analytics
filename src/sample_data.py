"""
Synthetic Sample Data Generator for SpendWise Analytics.

Generates a realistic, deterministic 12-month synthetic dataset (650+ records)
covering BOTH independent profiles:
  1. Student Profile (~310 transactions)
  2. Working Professional Profile (~350 transactions)

IMPORTANT DISCLAIMER:
All records produced by this module are 100% SYNTHETIC for testing, learning,
and portfolio demonstration. They do NOT represent real personal financial data.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

import config
from src import database


def _random_day(year: int, month: int, rng: random.Random, min_day: int = 1, max_day: int = 28) -> str:
    """Return a valid ISO date string within the given year and month."""
    day = rng.randint(min_day, min(max_day, 28))
    return date(year, month, day).isoformat()


def generate_student_transactions(year: int = 2026, seed: int = 42) -> list[dict]:
    """Generate ~310 realistic synthetic transactions for the Student profile."""
    rng = random.Random(seed)
    records: list[dict] = []

    for month in range(1, 13):
        # --- Recurring Income ---
        records.append({
            "date": date(year, month, 2).isoformat(),
            "description": "Monthly Pocket Money Allowance",
            "category": "Pocket Money",
            "amount": round(rng.uniform(7500, 8500), 2),
            "transaction_type": "Income",
            "payment_method": "Bank Transfer",
            "financial_stage": "Student",
            "notes": "Synthetic monthly family allowance",
        })
        if month in (1, 2, 3, 4, 7, 8, 9, 10, 11, 12):
            records.append({
                "date": date(year, month, 10).isoformat(),
                "description": "Weekend Tutoring / Lab Assistant Stipend",
                "category": "Part-time Income",
                "amount": round(rng.uniform(3500, 6500), 2),
                "transaction_type": "Income",
                "payment_method": "UPI",
                "financial_stage": "Student",
                "notes": "Synthetic part-time student earnings",
            })
        if month in (1, 8):
            records.append({
                "date": date(year, month, 15).isoformat(),
                "description": "Merit Scholarship Credit",
                "category": "Scholarship",
                "amount": 10000.00,
                "transaction_type": "Income",
                "payment_method": "Bank Transfer",
                "financial_stage": "Student",
                "notes": "Synthetic semester scholarship",
            })
        if month in (5, 11):
            records.append({
                "date": _random_day(year, month, rng, 12, 24),
                "description": "Mini Data Cleanup Freelance Gig",
                "category": "Freelance Income",
                "amount": round(rng.uniform(2500, 4500), 2),
                "transaction_type": "Income",
                "payment_method": "UPI",
                "financial_stage": "Student",
                "notes": "Synthetic campus/online project",
            })

        # --- Semester College Fees (Jan & Jul) ---
        if month in (1, 7):
            records.append({
                "date": date(year, month, 6).isoformat(),
                "description": f"Semester {'Odd' if month == 7 else 'Even'} Tuition & Exam Fee",
                "category": "College Fees",
                "amount": round(rng.choice([12500.0, 14000.0]), 2),
                "transaction_type": "Expense",
                "payment_method": "Net Banking",
                "financial_stage": "Student",
                "notes": "Synthetic university semester fee",
            })

        # --- Recurring Monthly Mobile Recharge & Subscriptions ---
        records.append({
            "date": date(year, month, 5).isoformat(),
            "description": "Prepaid Mobile Data Recharge",
            "category": "Mobile Recharge",
            "amount": rng.choice([299.0, 349.0, 399.0]),
            "transaction_type": "Expense",
            "payment_method": "UPI",
            "financial_stage": "Student",
            "notes": "Synthetic recurring mobile plan",
        })
        records.append({
            "date": date(year, month, 12).isoformat(),
            "description": "Spotify Student Subscription",
            "category": "Subscriptions",
            "amount": 59.00,
            "transaction_type": "Expense",
            "payment_method": "UPI",
            "financial_stage": "Student",
            "notes": "Synthetic recurring music plan",
        })
        if month % 2 == 0:
            records.append({
                "date": date(year, month, 18).isoformat(),
                "description": "Cloud Storage Plan (100 GB)",
                "category": "Subscriptions",
                "amount": 130.00,
                "transaction_type": "Expense",
                "payment_method": "Debit Card",
                "financial_stage": "Student",
                "notes": "Synthetic recurring cloud backup",
            })

        # --- Food (9-11 transactions/month) ---
        food_descs = [
            "College Canteen Lunch",
            "Campus Tea & Snacks",
            "Mess / Tiffin Meal",
            "Weekend Pizza with Friends",
            "Online Food Delivery Order",
            "Bakery & Breakfast Roll",
            "Juice Center & Cold Coffee",
        ]
        for _ in range(rng.randint(9, 11)):
            day_val = rng.randint(1, 28)
            is_weekend = date(year, month, day_val).weekday() >= 5
            amt = rng.uniform(220, 580) if is_weekend else rng.uniform(70, 260)
            records.append({
                "date": date(year, month, day_val).isoformat(),
                "description": rng.choice(food_descs),
                "category": "Food",
                "amount": round(amt, 2),
                "transaction_type": "Expense",
                "payment_method": rng.choices(["UPI", "Cash", "Debit Card"], weights=[72, 20, 8])[0],
                "financial_stage": "Student",
                "notes": "Synthetic daily student meal",
            })

        # --- Travel (4-6 transactions/month) ---
        travel_descs = [
            "Local Bus / Metro Pass",
            "Auto Rickshaw to Campus",
            "Train Ticket Home Visit",
            "Shared Cab to Exam Center",
        ]
        for _ in range(rng.randint(4, 6)):
            is_trip = rng.random() < 0.2
            amt = rng.uniform(650, 1450) if is_trip else rng.uniform(55, 220)
            records.append({
                "date": _random_day(year, month, rng),
                "description": "Intercity Train Ticket" if is_trip else rng.choice(travel_descs),
                "category": "Travel",
                "amount": round(amt, 2),
                "transaction_type": "Expense",
                "payment_method": rng.choices(["UPI", "Cash", "Debit Card"], weights=[68, 22, 10])[0],
                "financial_stage": "Student",
                "notes": "Synthetic student commute/travel",
            })

        # --- Stationery (1-2 transactions/month) ---
        stationery_descs = [
            "Notebooks & Lab Records",
            "Project Printing & Binding",
            "Reference Book Purchase",
            "Pens, Highlighters & Folders",
        ]
        for _ in range(rng.randint(1, 2)):
            records.append({
                "date": _random_day(year, month, rng),
                "description": rng.choice(stationery_descs),
                "category": "Stationery",
                "amount": round(rng.uniform(120, 780), 2),
                "transaction_type": "Expense",
                "payment_method": rng.choices(["UPI", "Cash"], weights=[60, 40])[0],
                "financial_stage": "Student",
                "notes": "Synthetic study material",
            })

        # --- Shopping (1-3 transactions/month; festive spikes in Oct/Nov) ---
        shop_count = rng.randint(2, 3) if month in (10, 11) else rng.randint(1, 2)
        shop_descs = [
            "Casual T-Shirt & Jeans",
            "Online Accessories Order",
            "Backpack / Footwear Purchase",
            "Earphones / USB Drive",
        ]
        for _ in range(shop_count):
            amt = rng.uniform(1400, 3200) if month in (10, 11) else rng.uniform(380, 1350)
            records.append({
                "date": _random_day(year, month, rng),
                "description": rng.choice(shop_descs),
                "category": "Shopping",
                "amount": round(amt, 2),
                "transaction_type": "Expense",
                "payment_method": rng.choices(["UPI", "Debit Card", "Credit Card"], weights=[55, 35, 10])[0],
                "financial_stage": "Student",
                "notes": "Synthetic student shopping",
            })

        # --- Entertainment (1-3 transactions/month) ---
        ent_descs = [
            "Cinema Movie Ticket",
            "Bowling / Arcade Outing",
            "College Fest Event Pass",
            "Weekend Cafe Hangout",
        ]
        for _ in range(rng.randint(1, 3)):
            records.append({
                "date": _random_day(year, month, rng),
                "description": rng.choice(ent_descs),
                "category": "Entertainment",
                "amount": round(rng.uniform(180, 650), 2),
                "transaction_type": "Expense",
                "payment_method": rng.choices(["UPI", "Cash"], weights=[75, 25])[0],
                "financial_stage": "Student",
                "notes": "Synthetic campus entertainment",
            })

        # --- Occasional Healthcare & Outlier events for IQR demo ---
        if month in (3, 7, 10):
            records.append({
                "date": _random_day(year, month, rng),
                "description": "Pharmacy & General Consultation",
                "category": "Healthcare",
                "amount": round(rng.uniform(250, 850), 2),
                "transaction_type": "Expense",
                "payment_method": "UPI",
                "financial_stage": "Student",
                "notes": "Synthetic medical expense",
            })

        # One clear statistical high-value purchase in September (laptop repair)
        if month == 9:
            records.append({
                "date": date(year, 9, 19).isoformat(),
                "description": "Laptop Screen Repair (Unexpected)",
                "category": "Shopping",
                "amount": 6850.00,
                "transaction_type": "Expense",
                "payment_method": "Debit Card",
                "financial_stage": "Student",
                "notes": "Synthetic high-expense event for IQR outlier detection",
            })

    return records


def generate_professional_transactions(year: int = 2026, seed: int = 108) -> list[dict]:
    """Generate ~350 realistic synthetic transactions for the Working Professional profile."""
    rng = random.Random(seed)
    records: list[dict] = []

    for month in range(1, 13):
        # --- Recurring Monthly Salary (slight appraisal bump from April) ---
        base_salary = 58000.0 if month < 4 else 63000.0
        records.append({
            "date": date(year, month, 1).isoformat(),
            "description": "Monthly Net Salary Credit",
            "category": "Salary",
            "amount": base_salary,
            "transaction_type": "Income",
            "payment_method": "Bank Transfer",
            "financial_stage": "Working Professional",
            "notes": "Synthetic monthly salary",
        })
        if month in (2, 4, 6, 9, 11):
            records.append({
                "date": _random_day(year, month, rng, 14, 25),
                "description": "Analytics Freelance Consulting",
                "category": "Freelance Income",
                "amount": round(rng.uniform(6000, 14000), 2),
                "transaction_type": "Income",
                "payment_method": "Bank Transfer",
                "financial_stage": "Working Professional",
                "notes": "Synthetic freelance income",
            })
        if month in (3, 12):
            records.append({
                "date": date(year, month, 27).isoformat(),
                "description": "Quarterly Performance Bonus",
                "category": "Bonus / Reimbursement",
                "amount": round(rng.uniform(12000, 18000), 2),
                "transaction_type": "Income",
                "payment_method": "Bank Transfer",
                "financial_stage": "Working Professional",
                "notes": "Synthetic corporate bonus",
            })

        # --- Fixed Monthly Commitments ---
        records.append({
            "date": date(year, month, 3).isoformat(),
            "description": "1BHK Apartment Monthly Rent",
            "category": "Rent",
            "amount": 16500.00,
            "transaction_type": "Expense",
            "payment_method": "Bank Transfer",
            "financial_stage": "Working Professional",
            "notes": "Synthetic recurring rent",
        })
        records.append({
            "date": date(year, month, 5).isoformat(),
            "description": "Home Fiber Broadband Bill",
            "category": "Utilities",
            "amount": 943.00,
            "transaction_type": "Expense",
            "payment_method": "Net Banking",
            "financial_stage": "Working Professional",
            "notes": "Synthetic recurring internet bill",
        })
        records.append({
            "date": date(year, month, 8).isoformat(),
            "description": "Electricity Utility Bill",
            "category": "Utilities",
            "amount": round(rng.uniform(1650, 3200) if month in (4, 5, 6) else rng.uniform(1100, 1850), 2),
            "transaction_type": "Expense",
            "payment_method": "UPI",
            "financial_stage": "Working Professional",
            "notes": "Synthetic monthly electricity bill",
        })
        records.append({
            "date": date(year, month, 10).isoformat(),
            "description": "Monthly Mutual Fund SIP Transfer",
            "category": "Savings",
            "amount": 10000.00 if month < 4 else 12000.00,
            "transaction_type": "Expense",
            "payment_method": "Bank Transfer",
            "financial_stage": "Working Professional",
            "notes": "Synthetic allocated savings/SIP transfer",
        })
        records.append({
            "date": date(year, month, 14).isoformat(),
            "description": "Netflix & Music Bundle",
            "category": "Subscriptions",
            "amount": 649.00,
            "transaction_type": "Expense",
            "payment_method": "Credit Card",
            "financial_stage": "Working Professional",
            "notes": "Synthetic recurring OTT subscription",
        })
        records.append({
            "date": date(year, month, 20).isoformat(),
            "description": "Cloud & Productivity Suite",
            "category": "Subscriptions",
            "amount": 499.00,
            "transaction_type": "Expense",
            "payment_method": "Credit Card",
            "financial_stage": "Working Professional",
            "notes": "Synthetic recurring software subscription",
        })

        # --- Groceries (4-5 transactions/month) ---
        groc_descs = [
            "Supermarket Monthly Staples",
            "Fresh Fruits & Vegetables",
            "Dairy & Bakery Refill",
            "Online Grocery Delivery",
        ]
        for _ in range(rng.randint(4, 5)):
            records.append({
                "date": _random_day(year, month, rng),
                "description": rng.choice(groc_descs),
                "category": "Groceries",
                "amount": round(rng.uniform(750, 1950), 2),
                "transaction_type": "Expense",
                "payment_method": rng.choices(["UPI", "Credit Card", "Debit Card"], weights=[55, 30, 15])[0],
                "financial_stage": "Working Professional",
                "notes": "Synthetic household groceries",
            })

        # --- Transport (5-7 transactions/month) ---
        trans_descs = [
            "Office Metro Card Recharge",
            "Petrol / Fuel Refill",
            "App Cab Ride to Office",
            "Cab Ride from Airport / Station",
        ]
        for _ in range(rng.randint(5, 7)):
            is_fuel = rng.random() < 0.35
            amt = rng.uniform(1100, 1850) if is_fuel else rng.uniform(180, 520)
            records.append({
                "date": _random_day(year, month, rng),
                "description": "Petrol / Fuel Refill" if is_fuel else rng.choice(trans_descs),
                "category": "Transport",
                "amount": round(amt, 2),
                "transaction_type": "Expense",
                "payment_method": rng.choices(["UPI", "Credit Card", "Debit Card"], weights=[50, 35, 15])[0],
                "financial_stage": "Working Professional",
                "notes": "Synthetic daily office commute",
            })

        # --- Food / Dining Out (5-7 transactions/month, higher on weekends) ---
        food_descs = [
            "Office Lunch Bowl",
            "Weekend Dinner Restaurant",
            "Coffee Shop & Work Snacks",
            "Online Dinner Delivery",
            "Team Lunch Outing",
        ]
        for _ in range(rng.randint(5, 7)):
            day_val = rng.randint(1, 28)
            is_weekend = date(year, month, day_val).weekday() >= 5
            amt = rng.uniform(750, 1650) if is_weekend else rng.uniform(220, 580)
            records.append({
                "date": date(year, month, day_val).isoformat(),
                "description": rng.choice(food_descs),
                "category": "Food",
                "amount": round(amt, 2),
                "transaction_type": "Expense",
                "payment_method": rng.choices(["Credit Card", "UPI", "Debit Card"], weights=[45, 45, 10])[0],
                "financial_stage": "Working Professional",
                "notes": "Synthetic dining out / work meals",
            })

        # --- Shopping (2-3 transactions/month, higher in Oct/Nov) ---
        shop_count = 3 if month in (10, 11) else 2
        shop_descs = [
            "Workwear / Formal Apparel",
            "Home Organizer & Kitchen Items",
            "Electronics Accessory",
            "Online Retail Order",
        ]
        for _ in range(shop_count):
            amt = rng.uniform(2800, 6200) if month in (10, 11) else rng.uniform(900, 2900)
            records.append({
                "date": _random_day(year, month, rng),
                "description": rng.choice(shop_descs),
                "category": "Shopping",
                "amount": round(amt, 2),
                "transaction_type": "Expense",
                "payment_method": rng.choices(["Credit Card", "UPI", "Debit Card"], weights=[55, 30, 15])[0],
                "financial_stage": "Working Professional",
                "notes": "Synthetic lifestyle shopping",
            })

        # --- Healthcare (1 transaction every other month) ---
        if month in (1, 3, 5, 7, 9, 11):
            records.append({
                "date": _random_day(year, month, rng),
                "description": rng.choice(["Pharmacy Prescription", "Dental Checkup", "Annual Lab Blood Test"]),
                "category": "Healthcare",
                "amount": round(rng.uniform(480, 2400), 2),
                "transaction_type": "Expense",
                "payment_method": rng.choices(["UPI", "Credit Card"], weights=[60, 40])[0],
                "financial_stage": "Working Professional",
                "notes": "Synthetic healthcare visit",
            })

        # --- Entertainment (1-2 transactions/month) ---
        for _ in range(rng.randint(1, 2)):
            records.append({
                "date": _random_day(year, month, rng),
                "description": rng.choice(["Movie Multiplex Tickets", "Concert / Live Event", "Weekend Sports Turf"]),
                "category": "Entertainment",
                "amount": round(rng.uniform(450, 1450), 2),
                "transaction_type": "Expense",
                "payment_method": rng.choices(["UPI", "Credit Card"], weights=[55, 45])[0],
                "financial_stage": "Working Professional",
                "notes": "Synthetic leisure activity",
            })

        # --- Occasional Upskilling / Education ---
        if month in (2, 8):
            records.append({
                "date": _random_day(year, month, rng),
                "description": "Online Data Analytics Certification",
                "category": "Education",
                "amount": round(rng.uniform(1999, 4499), 2),
                "transaction_type": "Expense",
                "payment_method": "Credit Card",
                "financial_stage": "Working Professional",
                "notes": "Synthetic upskilling investment",
            })

        # --- Two intentional statistical outlier spikes for IQR detection ---
        if month == 6:
            records.append({
                "date": date(year, 6, 16).isoformat(),
                "description": "Appliance Service & AC Repair",
                "category": "Utilities",
                "amount": 9200.00,
                "transaction_type": "Expense",
                "payment_method": "Credit Card",
                "financial_stage": "Working Professional",
                "notes": "Synthetic high-expense outlier for IQR demo",
            })
        if month == 10:
            records.append({
                "date": date(year, 10, 22).isoformat(),
                "description": "Festive Flight & Family Shopping",
                "category": "Shopping",
                "amount": 18500.00,
                "transaction_type": "Expense",
                "payment_method": "Credit Card",
                "financial_stage": "Working Professional",
                "notes": "Synthetic festive spike outlier for IQR demo",
            })

    return records


def generate_default_budgets(year: int = 2026) -> dict[str, dict[str, float]]:
    """Return realistic monthly category budgets for each built-in profile."""
    return {
        "Student": {
            "Food": 2600.0,
            "Travel": 1400.0,
            "Stationery": 700.0,
            "Shopping": 1800.0,
            "Entertainment": 1000.0,
            "Mobile Recharge": 400.0,
            "Subscriptions": 250.0,
            "Healthcare": 800.0,
            "College Fees": 14000.0,
        },
        "Working Professional": {
            "Rent": 16500.0,
            "Groceries": 6000.0,
            "Transport": 4500.0,
            "Food": 4000.0,
            "Utilities": 3500.0,
            "Healthcare": 2000.0,
            "Shopping": 5000.0,
            "Subscriptions": 1200.0,
            "Entertainment": 2000.0,
            "Education": 3000.0,
        },
    }


def export_sample_csvs(
    student_df: pd.DataFrame,
    prof_df: pd.DataFrame,
    output_dir: Path = config.SAMPLE_DATA_DIR,
) -> dict[str, Path]:
    """Save clean synthetic sample CSVs and a messy demo CSV for data-cleaning practice."""
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    s_path = output_dir / "synthetic_student_transactions.csv"
    student_df.to_csv(s_path, index=False)
    paths["student"] = s_path

    p_path = output_dir / "synthetic_professional_transactions.csv"
    prof_df.to_csv(p_path, index=False)
    paths["professional"] = p_path

    combined = pd.concat([student_df, prof_df], ignore_index=True).sort_values("date")
    c_path = output_dir / "synthetic_transactions_combined.csv"
    combined.to_csv(c_path, index=False)
    paths["combined"] = c_path

    # Build a small messy CSV so learners can immediately test Data Cleaning & Import
    messy_rows = [
        {"date": "12/01/2026", "description": "  swiggy dinner order  ", "category": "swiggy", "amount": "450.50", "transaction_type": "expense", "payment_method": "gpay", "financial_stage": "Student", "notes": "Mixed case & synonym"},
        {"date": "12/01/2026", "description": "  swiggy dinner order  ", "category": "swiggy", "amount": "450.50", "transaction_type": "expense", "payment_method": "gpay", "financial_stage": "Student", "notes": "Exact duplicate"},
        {"date": "2026-01-14", "description": "Metro Card Topup", "category": "metro", "amount": "₹500", "transaction_type": "Expense", "payment_method": "PhonePe", "financial_stage": "Student", "notes": "Currency symbol in amount"},
        {"date": "2026/01/18", "description": "", "category": "movies", "amount": "320", "transaction_type": "EXPENSE", "payment_method": "paytm", "financial_stage": "Student", "notes": "Missing description"},
        {"date": "not-a-date", "description": "Corrupted Date Row", "category": "Food", "amount": "199", "transaction_type": "Expense", "payment_method": "UPI", "financial_stage": "Student", "notes": "Invalid date"},
        {"date": "2026-01-20", "description": "Negative Refund Mistake", "category": "Shopping", "amount": "-750", "transaction_type": "Expense", "payment_method": "Debit Card", "financial_stage": "Student", "notes": "Negative amount"},
        {"date": "2026-01-22", "description": "Part-time Lab Help", "category": "stipend", "amount": "3000", "transaction_type": "income", "payment_method": "neft", "financial_stage": "Student", "notes": "Income synonym"},
        {"date": "2026-01-25", "description": "Invalid Type Entry", "category": "Food", "amount": "200", "transaction_type": "Transfer", "payment_method": "Cash", "financial_stage": "Student", "notes": "Invalid type"},
        {"date": "2026-01-27", "description": "Text Amount Error", "category": "Stationery", "amount": "ABC", "transaction_type": "Expense", "payment_method": "Cash", "financial_stage": "Student", "notes": "Non-numeric amount"},
        {"date": "2026-01-28", "description": "Bookstore Purchase", "category": "", "amount": "640", "transaction_type": "Expense", "payment_method": "", "financial_stage": "Student", "notes": "Missing category & payment method"},
    ]
    messy_path = output_dir / "messy_sample_for_cleaning_demo.csv"
    pd.DataFrame(messy_rows).to_csv(messy_path, index=False)
    paths["messy_demo"] = messy_path

    return paths


def seed_database_with_sample_data(
    db_path: Path | str = config.DB_PATH,
    force_reload: bool = False,
    year: int = 2026,
) -> dict[str, int]:
    """
    Initialize SQLite DB and seed synthetic transactions + budgets for both profiles.
    Skips inserting if sample records already exist unless `force_reload=True`.
    """
    database.init_db(db_path=db_path, seed_defaults=True)

    student_prof = database.get_profile_by_name("Student", db_path=db_path)
    work_prof = database.get_profile_by_name("Working Professional", db_path=db_path)
    assert student_prof is not None and work_prof is not None

    if force_reload:
        database.clear_sample_transactions(profile_id=student_prof["profile_id"], db_path=db_path)
        database.clear_sample_transactions(profile_id=work_prof["profile_id"], db_path=db_path)

    existing_student = database.get_profile_record_counts(student_prof["profile_id"], db_path=db_path)
    existing_work = database.get_profile_record_counts(work_prof["profile_id"], db_path=db_path)

    inserted = {"student": 0, "professional": 0, "budgets": 0}

    student_df = pd.DataFrame(generate_student_transactions(year=year))
    prof_df = pd.DataFrame(generate_professional_transactions(year=year))
    export_sample_csvs(student_df, prof_df)

    if existing_student["sample"] == 0:
        inserted["student"] = database.bulk_insert_transactions(
            profile_id=student_prof["profile_id"],
            df=student_df,
            is_sample=1,
            data_source="synthetic_sample",
            db_path=db_path,
        )

    if existing_work["sample"] == 0:
        inserted["professional"] = database.bulk_insert_transactions(
            profile_id=work_prof["profile_id"],
            df=prof_df,
            is_sample=1,
            data_source="synthetic_sample",
            db_path=db_path,
        )

    # Seed realistic monthly budgets for all 12 months
    budget_map = generate_default_budgets(year=year)
    for prof_name, prof_row in (("Student", student_prof), ("Working Professional", work_prof)):
        existing_budgets = database.get_budgets(prof_row["profile_id"], db_path=db_path)
        if existing_budgets.empty or force_reload:
            for month in range(1, 13):
                m_str = f"{year}-{month:02d}"
                for category, amount in budget_map[prof_name].items():
                    # Only seed College Fees budget in semester fee months (Jan, Jul)
                    if category == "College Fees" and month not in (1, 7):
                        continue
                    database.upsert_budget(
                        profile_id=prof_row["profile_id"],
                        category=category,
                        month=m_str,
                        monthly_budget=amount,
                        notes="Synthetic demo monthly budget",
                        is_sample=1,
                        db_path=db_path,
                    )
                    inserted["budgets"] += 1

    return inserted


if __name__ == "__main__":
    result = seed_database_with_sample_data(force_reload=True)
    print("Synthetic sample data seeded successfully:", result)
