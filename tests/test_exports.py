"""
Unit tests for core/export_manager.py and PDF/Excel generation.
"""
import io
import pytest
import pandas as pd
import openpyxl
from core.export_manager import ExportManager


@pytest.fixture
def sample_export_data():
    df = pd.DataFrame({
        "id": [1, 2, 3],
        "category": ["A", "B", "C"],
        "revenue": [100.0, 200.0, 300.0]
    })
    metadata = {
        "filename": "sample.csv",
        "row_count": 3,
        "col_count": 3,
        "memory_usage_formatted": "1 KB",
        "columns": [
            {"name": "id", "role": "numeric_discrete", "dtype": "int64", "unique_count": 3, "missing_count": 0, "missing_pct": 0.0},
            {"name": "category", "role": "categorical", "dtype": "object", "unique_count": 3, "missing_count": 0, "missing_pct": 0.0},
            {"name": "revenue", "role": "numeric_continuous", "dtype": "float64", "unique_count": 3, "missing_count": 0, "missing_pct": 0.0}
        ]
    }
    quality = {
        "quality_score": 95.0,
        "missing_summary": {"overall_missing_pct": 0.0},
        "duplicate_summary": {"duplicate_rows_count": 0},
        "outlier_summary": {}
    }
    kpis = [
        {"title": "Total Records", "value": "3", "calculation_method": "COUNT(rows)", "explanation": "Total active rows"},
        {"title": "Total Revenue", "value": "$600", "calculation_method": "SUM(revenue)", "explanation": "Total revenue"}
    ]
    stats_df = pd.DataFrame({
        "Count": [3], "Mean": [200.0], "Std Dev": [100.0], "Min": [100.0], "Median": [200.0], "Max": [300.0]
    }, index=["revenue"])
    insights = [
        {"title": "Top Category", "description": "Category C generated highest revenue", "evidence": "SUM(revenue) = 300"}
    ]
    return df, metadata, quality, kpis, stats_df, insights


def test_generate_csv_bytes(sample_export_data):
    df = sample_export_data[0]
    csv_bytes = ExportManager.generate_csv_bytes(df)
    assert len(csv_bytes) > 0
    decoded = csv_bytes.decode("utf-8")
    assert "revenue" in decoded
    assert "300.0" in decoded


def test_generate_excel_workbook(sample_export_data):
    df, metadata, quality, kpis, stats_df, _ = sample_export_data
    excel_bytes = ExportManager.generate_excel_workbook(
        df=df,
        metadata=metadata,
        quality_report=quality,
        kpis=kpis,
        stats_df=stats_df
    )
    assert len(excel_bytes) > 0

    # Load with openpyxl to verify sheet integrity
    bio = io.BytesIO(excel_bytes)
    wb = openpyxl.load_workbook(bio)
    sheet_names = wb.sheetnames
    assert "Executive Summary" in sheet_names
    assert "Data Quality & Schema" in sheet_names
    assert "Descriptive Statistics" in sheet_names
    assert "Active Data Sample" in sheet_names


def test_generate_pdf_report(sample_export_data):
    df, metadata, quality, kpis, _, insights = sample_export_data
    pdf_bytes = ExportManager.generate_pdf_report(
        df=df,
        metadata=metadata,
        quality_report=quality,
        kpis=kpis,
        executive_summary="Executive summary test narrative.",
        insights=insights
    )
    assert len(pdf_bytes) > 0
    assert pdf_bytes.startswith(b"%PDF")
