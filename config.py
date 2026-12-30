"""
Central configuration module for SpendWise Analytics.

Stores directory paths, theme palette constants, profile defaults,
canonical category mappings, payment methods, and analytical thresholds.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Project Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
SQL_DIR = BASE_DIR / "sql"
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
SAMPLE_DATA_DIR = DATA_DIR / "sample"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
POWERBI_EXPORT_DIR = BASE_DIR / "powerbi_export"
REPORTS_DIR = BASE_DIR / "reports"
DOCS_DIR = BASE_DIR / "docs"
ASSETS_DIR = BASE_DIR / "assets"

DB_PATH = DATA_DIR / "spendwise.db"
SCHEMA_SQL_PATH = SQL_DIR / "schema.sql"
ANALYSIS_SQL_PATH = SQL_DIR / "analysis_queries.sql"

# Ensure required runtime directories exist whenever config is imported
for _dir in (
    RAW_DATA_DIR,
    SAMPLE_DATA_DIR,
    PROCESSED_DATA_DIR,
    POWERBI_EXPORT_DIR,
    REPORTS_DIR,
    ASSETS_DIR,
):
    _dir.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Application Metadata & Display Settings
# ---------------------------------------------------------------------------
APP_NAME = "SpendWise Analytics"
APP_TAGLINE = "Personal Finance & Expense Intelligence System"
APP_VERSION = "1.0.0"

CURRENCY_SYMBOL = "₹"
CURRENCY_CODE = "INR"

# ---------------------------------------------------------------------------
# Visual Theme Palette (Dark Navy & Violet)
# ---------------------------------------------------------------------------
THEME = {
    "bg_primary": "#0B1020",
    "bg_secondary": "#131B31",
    "bg_card": "#16203A",
    "border": "#263254",
    "accent_primary": "#7C3AED",
    "accent_secondary": "#A78BFA",
    "accent_cyan": "#38BDF8",
    "text_primary": "#F1F5F9",
    "text_muted": "#94A3B8",
    "income": "#10B981",
    "expense": "#F43F5E",
    "warning": "#F59E0B",
    "savings": "#6366F1",
}

CHART_COLOR_SEQUENCE = [
    "#7C3AED",
    "#38BDF8",
    "#10B981",
    "#F59E0B",
    "#F43F5E",
    "#A78BFA",
    "#EC4899",
    "#14B8A6",
    "#6366F1",
    "#FB923C",
]

# ---------------------------------------------------------------------------
# Analytical Constants & Business Rules
# ---------------------------------------------------------------------------
BUDGET_WARNING_THRESHOLD = 0.80   # 80% utilization -> Amber warning
BUDGET_EXCEEDED_THRESHOLD = 1.00  # 100% utilization -> Red alert
IQR_MULTIPLIER = 1.5              # Standard Tukey fence multiplier for outliers
RECURRING_MIN_OCCURRENCES = 2     # Minimum separate months to qualify as recurring
SAVINGS_CATEGORY_NAME = "Savings" # Outflows categorized here are tracked separately from consumption

VALID_TRANSACTION_TYPES = ("Income", "Expense")
VALID_FINANCIAL_STAGES = ("Student", "Working Professional", "Other")
VALID_PAYMENT_METHODS = (
    "UPI",
    "Debit Card",
    "Credit Card",
    "Bank Transfer",
    "Net Banking",
    "Cash",
)
VALID_DATA_SOURCES = (
    "synthetic_sample",
    "manual",
    "csv_import",
    "excel_import",
)

# ---------------------------------------------------------------------------
# Profile Definitions (Extensible: users can add additional profiles in UI)
# ---------------------------------------------------------------------------
DEFAULT_PROFILES = [
    {
        "profile_name": "Student",
        "financial_stage": "Student",
        "currency": CURRENCY_CODE,
        "description": "University student tracking pocket money, part-time income, college fees, and campus life spending.",
        "is_default": 1,
    },
    {
        "profile_name": "Working Professional",
        "financial_stage": "Working Professional",
        "currency": CURRENCY_CODE,
        "description": "Salaried professional tracking salary, rent, groceries, utilities, healthcare, lifestyle, and savings.",
        "is_default": 0,
    },
]

# ---------------------------------------------------------------------------
# Canonical Categories & Classifications
# spending_class: Income | Essential | Discretionary | Savings
# ---------------------------------------------------------------------------
DEFAULT_CATEGORIES = [
    # Student Income
    ("Part-time Income", "Income", "Income", "Student", "Tutoring, internships, or campus jobs"),
    ("Pocket Money", "Income", "Income", "Student", "Regular monthly family allowance"),
    ("Scholarship", "Income", "Income", "Student", "Academic grants or fee waivers"),
    # Shared Income
    ("Freelance Income", "Income", "Income", "Both", "Project-based or gig income"),
    # Working Professional Income
    ("Salary", "Income", "Income", "Working Professional", "Monthly net salary credit"),
    ("Bonus / Reimbursement", "Income", "Income", "Working Professional", "Performance bonus or expense reimbursement"),
    # Student Essential Expenses
    ("College Fees", "Expense", "Essential", "Student", "Tuition, semester, exam, and lab fees"),
    ("Stationery", "Expense", "Essential", "Student", "Books, notebooks, printing, and study supplies"),
    ("Mobile Recharge", "Expense", "Essential", "Student", "Prepaid/postpaid mobile and data plans"),
    ("Travel", "Expense", "Essential", "Student", "Intercity travel, bus passes, train tickets, and commuting"),
    # Shared Essential Expenses
    ("Food", "Expense", "Essential", "Both", "Meals, canteen, restaurants, and daily food delivery"),
    ("Healthcare", "Expense", "Essential", "Both", "Doctor visits, pharmacy, checkups, and health needs"),
    # Working Professional Essential Expenses
    ("Rent", "Expense", "Essential", "Working Professional", "Monthly apartment or PG rent"),
    ("Groceries", "Expense", "Essential", "Working Professional", "Supermarket, vegetables, and household staples"),
    ("Transport", "Expense", "Essential", "Working Professional", "Fuel, metro, cab, and office commute"),
    ("Utilities", "Expense", "Essential", "Working Professional", "Electricity, broadband, gas, and water bills"),
    ("Education", "Expense", "Essential", "Both", "Courses, certifications, and upskilling"),
    # Shared Discretionary Expenses
    ("Shopping", "Expense", "Discretionary", "Both", "Clothing, gadgets, accessories, and online orders"),
    ("Entertainment", "Expense", "Discretionary", "Both", "Movies, gaming, events, and outings"),
    ("Subscriptions", "Expense", "Discretionary", "Both", "Streaming, cloud, music, and software apps"),
    # Dedicated Savings Transfer Category
    ("Savings", "Expense", "Savings", "Working Professional", "Allocated transfers into FD, RD, mutual funds, or emergency fund"),
]

# Synonym mapping used by data cleaning to normalize messy user/CSV categories
CATEGORY_SYNONYMS = {
    # Food & Groceries
    "food & dining": "Food",
    "dining": "Food",
    "meals": "Food",
    "restaurant": "Food",
    "restaurants": "Food",
    "canteen": "Food",
    "mess": "Food",
    "coffee": "Food",
    "snacks": "Food",
    "swiggy": "Food",
    "zomato": "Food",
    "grocery": "Groceries",
    "groceries & staples": "Groceries",
    "supermarket": "Groceries",
    # Travel & Transport
    "commute": "Transport",
    "transportation": "Transport",
    "cab": "Transport",
    "uber": "Transport",
    "ola": "Transport",
    "fuel": "Transport",
    "petrol": "Transport",
    "metro": "Transport",
    "bus": "Travel",
    "train": "Travel",
    "flight": "Travel",
    "trip": "Travel",
    # Housing & Utilities
    "house rent": "Rent",
    "room rent": "Rent",
    "pg rent": "Rent",
    "accommodation": "Rent",
    "electricity": "Utilities",
    "internet": "Utilities",
    "wifi": "Utilities",
    "broadband": "Utilities",
    "water bill": "Utilities",
    "utility": "Utilities",
    "bills": "Utilities",
    # Mobile & Education
    "mobile": "Mobile Recharge",
    "recharge": "Mobile Recharge",
    "phone bill": "Mobile Recharge",
    "data pack": "Mobile Recharge",
    "tuition": "College Fees",
    "fees": "College Fees",
    "semester fees": "College Fees",
    "college fee": "College Fees",
    "books": "Stationery",
    "notebook": "Stationery",
    "notebooks": "Stationery",
    "supplies": "Stationery",
    "course": "Education",
    "courses": "Education",
    "certification": "Education",
    # Health
    "medical": "Healthcare",
    "medicine": "Healthcare",
    "pharmacy": "Healthcare",
    "doctor": "Healthcare",
    "health": "Healthcare",
    # Lifestyle
    "clothes": "Shopping",
    "clothing": "Shopping",
    "amazon": "Shopping",
    "flipkart": "Shopping",
    "myntra": "Shopping",
    "movies": "Entertainment",
    "movie": "Entertainment",
    "games": "Entertainment",
    "gaming": "Entertainment",
    "fun": "Entertainment",
    "outing": "Entertainment",
    "netflix": "Subscriptions",
    "spotify": "Subscriptions",
    "subscription": "Subscriptions",
    "streaming": "Subscriptions",
    "ott": "Subscriptions",
    # Income
    "paycheck": "Salary",
    "monthly salary": "Salary",
    "stipend": "Part-time Income",
    "part time": "Part-time Income",
    "part-time": "Part-time Income",
    "internship": "Part-time Income",
    "allowance": "Pocket Money",
    "pocketmoney": "Pocket Money",
    "freelance": "Freelance Income",
    "gig": "Freelance Income",
    "bonus": "Bonus / Reimbursement",
    "reimbursement": "Bonus / Reimbursement",
    # Savings
    "saving": "Savings",
    "investment": "Savings",
    "mutual fund": "Savings",
    "sip": "Savings",
    "fd": "Savings",
    "emergency fund": "Savings",
}

PAYMENT_METHOD_SYNONYMS = {
    "gpay": "UPI",
    "google pay": "UPI",
    "phonepe": "UPI",
    "paytm": "UPI",
    "bhim": "UPI",
    "upi": "UPI",
    "debit": "Debit Card",
    "debitcard": "Debit Card",
    "dc": "Debit Card",
    "credit": "Credit Card",
    "creditcard": "Credit Card",
    "cc": "Credit Card",
    "neft": "Bank Transfer",
    "imps": "Bank Transfer",
    "rtgs": "Bank Transfer",
    "transfer": "Bank Transfer",
    "bank": "Bank Transfer",
    "netbanking": "Net Banking",
    "net bank": "Net Banking",
    "online banking": "Net Banking",
    "cash": "Cash",
}

# Essential / Discretionary lookup built from DEFAULT_CATEGORIES
CATEGORY_CLASS_MAP = {
    name: spending_class for name, _ctype, spending_class, _stage, _desc in DEFAULT_CATEGORIES
}
