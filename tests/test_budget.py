"""Tests for budget performance calculations and threshold indicators."""

import pandas as pd
import pytest

from src import budget


def test_budget_evaluation_statuses_and_overspend(sample_transactions_df):
    budgets_df = pd.DataFrame([
        # Jan 2026: Rent actual 15000 vs 20000 -> 75% Healthy
        {"month": "2026-01", "category": "Rent", "monthly_budget": 20000.0},
        # Jan 2026: Food actual 2000 vs 2200 -> 90.91% Warning (>=80%)
        {"month": "2026-01", "category": "Food", "monthly_budget": 2200.0},
        # Jan 2026: Subscriptions actual 500 vs 400 -> 125% Exceeded (>100%)
        {"month": "2026-01", "category": "Subscriptions", "monthly_budget": 400.0},
    ])

    perf = budget.evaluate_budget_performance(sample_transactions_df, budgets_df, month="2026-01")
    perf_map = perf.set_index("category")

    assert perf_map.loc["Rent", "status"] == "Healthy"
    assert perf_map.loc["Rent", "utilization_pct"] == pytest.approx(75.0)
    assert perf_map.loc["Rent", "remaining_budget"] == pytest.approx(5000.0)
    assert perf_map.loc["Rent", "overspend_amount"] == pytest.approx(0.0)

    assert perf_map.loc["Food", "status"] == "Warning"
    assert perf_map.loc["Food", "utilization_pct"] == pytest.approx(90.91, abs=0.01)

    assert perf_map.loc["Subscriptions", "status"] == "Exceeded"
    assert perf_map.loc["Subscriptions", "overspend_amount"] == pytest.approx(100.0)
    assert perf_map.loc["Subscriptions", "remaining_budget"] == pytest.approx(-100.0)

    totals = budget.summarize_budget_totals(perf)
    assert totals["exceeded_count"] == 1
    assert totals["warning_count"] == 1
    assert totals["healthy_count"] == 1
    assert totals["total_overspend"] == pytest.approx(100.0)


def test_find_unbudgeted_expenses(sample_transactions_df):
    budgets_df = pd.DataFrame([
        {"month": "2026-02", "category": "Rent", "monthly_budget": 16000.0},
    ])
    unb = budget.find_unbudgeted_expenses(sample_transactions_df, budgets_df, month="2026-02")
    cats = set(unb["category"].tolist())
    assert "Shopping" in cats
    assert "Subscriptions" in cats
    assert "Rent" not in cats
    assert "Savings" not in cats  # Savings transfer excluded from consumption
