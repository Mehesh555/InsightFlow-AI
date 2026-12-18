"""
Unit tests for core/metrics.py.
"""
import pytest
import pandas as pd
import numpy as np
from core.metrics import MetricEngine


def test_generate_kpis_numeric_and_dates():
    dates = pd.date_range("2024-01-01", periods=10, freq="D")
    df = pd.DataFrame({
        "order_date": dates,
        "revenue": [100, 120, 150, 180, 200, 220, 250, 300, 350, 400],
        "category": ["Tech", "Tech", "Office", "Office", "Tech", "Office", "Tech", "Tech", "Office", "Tech"],
        "customer_id": [f"CUST-{i}" for i in range(10)]
    })

    kpis = MetricEngine.generate_kpis(df, primary_metric="revenue", target_date="order_date")
    titles = [k.title for k in kpis]

    assert "Total Records" in titles
    assert "Data Completeness" in titles
    assert any("Total" in t for t in titles)
    assert any("Avg" in t for t in titles)
    assert any("Top" in t for t in titles)

    # Check that calculation method is populated
    for k in kpis:
        assert k.calculation_method != ""
        assert k.explanation != ""


def test_generate_kpis_categorical_only():
    df = pd.DataFrame({
        "status": ["Completed", "Completed", "Pending", "Failed"],
        "region": ["North", "South", "North", "East"]
    })

    kpis = MetricEngine.generate_kpis(df)
    titles = [k.title for k in kpis]

    assert "Total Records" in titles
    assert any("Most Common" in t for t in titles)


def test_kpi_zero_division_safety():
    df = pd.DataFrame({
        "metric_zero": [0.0, 0.0, 0.0],
        "cat": ["A", "B", "C"]
    })
    kpis = MetricEngine.generate_kpis(df, primary_metric="metric_zero")
    assert len(kpis) > 0
    # No NaN or Infinite values in output
    for k in kpis:
        assert "nan" not in str(k.value).lower()
        assert "inf" not in str(k.value).lower()
