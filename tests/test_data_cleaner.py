"""
Unit tests for core/data_cleaner.py.
"""
import pytest
import pandas as pd
import numpy as np
from core.data_cleaner import DataQualityReport, DataCleaner


@pytest.fixture
def dirty_sample_df():
    data = {
        "id": [1, 2, 3, 4, 5, 5],
        "category": ["Alpha", "alpha", "  Alpha  ", "Beta", None, None],
        "amount": [100.0, 150.0, 120.0, 9999.0, np.nan, np.nan],
        "constant_col": [42, 42, 42, 42, 42, 42]
    }
    return pd.DataFrame(data)


def test_data_quality_report_detects_issues(dirty_sample_df):
    report = DataQualityReport(dirty_sample_df)
    res = report.to_dict()

    assert res["quality_score"] < 100.0
    assert res["duplicate_summary"]["duplicate_rows_count"] >= 1
    assert "constant_col" in res["constant_columns"]
    assert res["missing_summary"]["total_missing_cells"] > 0
    assert len(res["recommendations"]) > 0


def test_remove_duplicates():
    df = pd.DataFrame({"x": [1, 1, 2, 3], "y": ["a", "a", "b", "c"]})
    cleaned, removed = DataCleaner.remove_duplicates(df)
    assert len(cleaned) == 3
    assert removed == 1


def test_drop_constant_columns(dirty_sample_df):
    cleaned, dropped = DataCleaner.drop_constant_columns(dirty_sample_df)
    assert "constant_col" in dropped
    assert "constant_col" not in cleaned.columns


def test_fill_missing_median():
    df = pd.DataFrame({"val": [10.0, 20.0, 30.0, np.nan]})
    cleaned, filled = DataCleaner.fill_missing(df, "val", strategy="median")
    assert filled == 1
    assert cleaned["val"].iloc[3] == 20.0
    assert cleaned["val"].isna().sum() == 0


def test_fill_missing_drop_rows():
    df = pd.DataFrame({"val": [10.0, 20.0, np.nan]})
    cleaned, dropped = DataCleaner.fill_missing(df, "val", strategy="drop_rows")
    assert dropped == 1
    assert len(cleaned) == 2


def test_handle_outliers_capping():
    # Large sequence with 1 extreme outlier
    values = [10.0] * 50 + [1000.0]
    df = pd.DataFrame({"num": values})
    cleaned, affected = DataCleaner.handle_outliers(df, "num", action="cap")
    assert affected >= 1
    assert cleaned["num"].max() < 1000.0


def test_standardize_categories():
    df = pd.DataFrame({"dept": [" sales ", "SALES", "Sales", "marketing"]})
    cleaned, count = DataCleaner.standardize_categories(df, "dept", case="title")
    assert count >= 1
    assert set(cleaned["dept"].unique()) == {"Sales", "Marketing"}
