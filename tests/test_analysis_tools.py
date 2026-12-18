"""
Unit tests for core/analysis_tools.py.
"""
import pytest
import pandas as pd
import numpy as np
from core.analysis_tools import AnalysisTools


def test_descriptive_stats():
    df = pd.DataFrame({
        "num1": [10, 20, 30, 40, 50],
        "num2": [5.5, 6.5, 7.5, 8.5, 9.5]
    })
    stats_df = AnalysisTools.get_descriptive_stats(df)
    assert len(stats_df) == 2
    assert "Mean" in stats_df.columns
    assert "Median" in stats_df.columns
    assert "IQR" in stats_df.columns
    assert stats_df.loc["num1", "Mean"] == 30.0


def test_correlations_and_pairs():
    np.random.seed(42)
    x = np.linspace(1, 100, 50)
    y = x * 2.5 + np.random.normal(0, 5, 50)
    df = pd.DataFrame({"x": x, "y": y, "z": np.random.uniform(0, 10, 50)})

    matrix, pairs = AnalysisTools.get_correlations(df)
    assert not matrix.empty
    assert len(pairs) > 0
    top_pair = pairs[0]
    assert top_pair["col1"] in ["x", "y"] and top_pair["col2"] in ["x", "y"]
    assert top_pair["correlation"] > 0.8
    assert top_pair["is_significant"] is True


def test_groupby_aggregation():
    df = pd.DataFrame({
        "dept": ["Engineering", "Engineering", "Sales", "Sales", "HR"],
        "salary": [100000, 120000, 80000, 90000, 70000]
    })

    grouped, summary = AnalysisTools.run_groupby_aggregation(
        df, group_col="dept", metric_col="salary", agg_func="sum"
    )

    assert summary["top_category"] == "Engineering"
    assert summary["top_value"] == 220000
    assert summary["bottom_category"] == "HR"
    assert summary["bottom_value"] == 70000


def test_time_series_trend():
    dates = pd.date_range("2024-01-01", periods=12, freq="W")
    df = pd.DataFrame({
        "date": dates,
        "traffic": [100, 110, 125, 140, 160, 175, 190, 210, 230, 245, 260, 280]
    })

    ts, summary = AnalysisTools.analyze_time_series(df, date_col="date", metric_col="traffic")
    assert not ts.empty
    assert summary["direction"] == "Upward"
    assert summary["slope"] > 0
    assert summary["overall_growth_pct"] > 0


def test_anomaly_detection_zscore():
    normal_data = [50] * 30
    df = pd.DataFrame({"val": normal_data + [500]})  # Extreme outlier

    anomalies = AnalysisTools.detect_anomalies(df, "val", threshold_std=3.0)
    assert len(anomalies) == 1
    assert anomalies["val"].iloc[0] == 500
