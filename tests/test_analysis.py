"""Tests for KPI calculations, monthly summaries, savings, recurring & IQR outliers."""

import pandas as pd
import pytest

from src import analysis, anomaly_detection, insights


def test_calculate_kpis_excludes_savings_transfers_from_expenses(sample_transactions_df):
    kpis = analysis.calculate_kpis(sample_transactions_df)

    # Income: 50,000 * 2 = 100,000
    assert kpis["total_income"] == pytest.approx(100000.0)
    # Consumption expenses: Jan (15000+2000+500=17500) + Feb (15000+500+4500=20000) = 37500
    assert kpis["total_expenses"] == pytest.approx(37500.0)
    # Allocated savings transfers tracked separately: 10000 * 2 = 20000
    assert kpis["allocated_savings"] == pytest.approx(20000.0)
    # Net savings = 100000 - 37500 = 62500
    assert kpis["net_savings"] == pytest.approx(62500.0)
    assert kpis["unallocated_cash"] == pytest.approx(42500.0)
    assert kpis["savings_rate"] == pytest.approx(62.5)
    assert kpis["top_category"] == "Rent"
    assert kpis["top_category_amount"] == pytest.approx(30000.0)


def test_monthly_summary_and_mom_growth(sample_transactions_df):
    m = analysis.monthly_summary(sample_transactions_df)
    assert list(m["month"]) == ["2026-01", "2026-02"]
    assert m.loc[0, "total_expenses"] == pytest.approx(17500.0)
    assert m.loc[1, "total_expenses"] == pytest.approx(20000.0)
    assert pd.isna(m.loc[0, "mom_expense_growth_pct"])
    # (20000 - 17500) / 17500 * 100 = 14.29%
    assert m.loc[1, "mom_expense_growth_pct"] == pytest.approx(14.29, abs=0.01)


def test_savings_trend_cumulative(sample_transactions_df):
    s = analysis.savings_trend_summary(sample_transactions_df)
    assert s.loc[0, "net_savings"] == pytest.approx(32500.0)
    assert s.loc[1, "net_savings"] == pytest.approx(30000.0)
    assert s.loc[1, "cumulative_savings"] == pytest.approx(62500.0)


def test_category_summary_shares_sum_to_100(sample_transactions_df):
    c = analysis.category_summary(sample_transactions_df)
    assert c["share_pct"].sum() == pytest.approx(100.0, abs=0.05)


def test_recurring_expense_detection(sample_transactions_df):
    rec = anomaly_detection.detect_recurring_expenses(sample_transactions_df, min_months=2)
    descs = set(rec["description"].tolist())
    assert "Apartment Rent" in descs
    assert "Netflix Bundle" in descs
    assert "Mutual Fund SIP" in descs
    assert "Gadget Purchase" not in descs


def test_iqr_outlier_detection_flags_only_statistical_extreme():
    # Stable small expenses around 100-150 plus one huge 5000 spike
    rows = [
        {"date": f"2026-01-{i:02d}", "description": f"Meal {i}", "category": "Food", "amount": 100.0 + (i % 4) * 15, "transaction_type": "Expense", "payment_method": "UPI", "spending_class": "Essential"}
        for i in range(1, 13)
    ]
    rows.append({"date": "2026-01-20", "description": "Emergency Repair", "category": "Utilities", "amount": 5000.0, "transaction_type": "Expense", "payment_method": "Credit Card", "spending_class": "Essential"})
    df = pd.DataFrame(rows)

    outliers, stats = anomaly_detection.detect_high_expense_outliers_iqr(df, multiplier=1.5, mode="global")
    assert stats["outlier_count"] == 1
    assert outliers.iloc[0]["description"] == "Emergency Repair"
    assert outliers.iloc[0]["amount"] > stats["upper_fence"]


def test_rule_based_insights_non_empty(sample_transactions_df):
    result = insights.generate_insights(sample_transactions_df, profile_name="Working Professional")
    assert len(result) >= 3
    titles = " ".join(r["title"] for r in result)
    assert "Savings" in titles
    assert "Rent" in titles
