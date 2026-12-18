"""
Unit tests for core/file_loader.py.
"""
import io
import pytest
import pandas as pd
from core.file_loader import FileLoader
from core.validators import ValidationError


def test_load_valid_csv():
    csv_data = "col_a,col_b,col_c\n1,alpha,2024-01-01\n2,beta,2024-01-02\n3,gamma,2024-01-03"
    df, meta = FileLoader.load_file(csv_data.encode("utf-8"), "test_file.csv")

    assert len(df) == 3
    assert len(df.columns) == 3
    assert meta["row_count"] == 3
    assert meta["col_count"] == 3
    assert meta["filename"] == "test_file.csv"
    assert "numeric" in meta["column_types"]


def test_load_csv_duplicate_columns():
    csv_data = "metric,category,metric\n10,A,100\n20,B,200"
    df, meta = FileLoader.load_file(csv_data.encode("utf-8"), "dupe_cols.csv")

    assert len(df.columns) == 3
    assert "metric" in df.columns
    assert "metric_2" in df.columns
    assert "metric" in meta["duplicate_columns_fixed"]


def test_load_empty_file():
    empty_data = b""
    with pytest.raises(ValidationError) as exc:
        FileLoader.load_file(empty_data, "empty.csv")
    assert "empty" in str(exc.value).lower()


def test_load_unsupported_extension():
    data = b"some data"
    with pytest.raises(ValidationError) as exc:
        FileLoader.load_file(data, "malicious.exe")
    assert "unsupported" in str(exc.value).lower()


def test_safe_numeric_inference_with_currency_symbols():
    csv_data = 'product,revenue\nItemA,"$1,250.50"\nItemB,"$3,400.00"\nItemC,"$500.00"'
    df, meta = FileLoader.load_file(csv_data.encode("utf-8"), "sales.csv")

    assert pd.api.types.is_numeric_dtype(df["revenue"])
    assert df["revenue"].iloc[0] == 1250.50
    assert df["revenue"].iloc[1] == 3400.00


def test_load_excel_multisheet(tmp_path):
    excel_path = tmp_path / "multisheet.xlsx"
    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        pd.DataFrame({"x": [1, 2], "y": [3, 4]}).to_excel(writer, sheet_name="SheetA", index=False)
        pd.DataFrame({"a": ["m", "n"], "b": [10, 20]}).to_excel(writer, sheet_name="SheetB", index=False)

    with open(excel_path, "rb") as f:
        file_bytes = f.read()

    sheets = FileLoader.get_excel_sheets(file_bytes, "multisheet.xlsx")
    assert "SheetA" in sheets
    assert "SheetB" in sheets

    df_b, meta_b = FileLoader.load_file(file_bytes, "multisheet.xlsx", sheet_name="SheetB")
    assert "a" in df_b.columns
    assert "b" in df_b.columns
    assert len(df_b) == 2
