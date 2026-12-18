"""
Unit tests for core/validators.py.
"""
import pytest
import pandas as pd
from core.validators import (
    validate_file_metadata,
    validate_dataframe,
    validate_column_exists,
    validate_columns_exist,
    sanitize_column_name
)


def test_validate_file_metadata_valid():
    valid, err = validate_file_metadata("sales.csv", 1024)
    assert valid is True
    assert err is None


def test_validate_file_metadata_invalid_ext():
    valid, err = validate_file_metadata("malware.exe", 1024)
    assert valid is False
    assert "Unsupported" in err


def test_validate_file_metadata_empty_bytes():
    valid, err = validate_file_metadata("empty.xlsx", 0)
    assert valid is False
    assert "empty" in err.lower()


def test_validate_dataframe_empty():
    valid, err = validate_dataframe(pd.DataFrame())
    assert valid is False
    assert "contains no records" in err


def test_validate_column_exists():
    df = pd.DataFrame({"col_a": [1, 2], "col_b": [3, 4]})
    assert validate_column_exists(df, "col_a") is True
    assert validate_column_exists(df, "col_c") is False


def test_validate_columns_exist():
    df = pd.DataFrame({"x": [1], "y": [2]})
    all_valid, missing = validate_columns_exist(df, ["x", "y"])
    assert all_valid is True
    assert len(missing) == 0

    all_valid2, missing2 = validate_columns_exist(df, ["x", "unknown"])
    assert all_valid2 is False
    assert "unknown" in missing2


def test_sanitize_column_name():
    assert sanitize_column_name("  Total Sales  ") == "Total Sales"
    assert sanitize_column_name("") == "unnamed_column"
