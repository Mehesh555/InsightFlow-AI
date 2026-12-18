"""
Regression test suite for InsightFlow AI bug fixes.
Covers:
- BUG 1: KPI Card HTML indentation, escaping, neutral deltas, and rendering safety
- BUG 2: PyArrow serialization safety on mixed-type samples (e.g. 'CAR106713' vs float)
- BUG 3 & 4: Column role classification, ID suppression in charts, cardinality limits, performance
- BUG 5: Non-additive metric handling (Avg/Median vs Sum), unit formatting (Lakhs, currency)
- BUG 6 & 7: Zero-row filter safety, dataset session state isolation
- Performance benchmark on 25,000-row Car_Sales.csv (< 10 seconds)
"""
import time
from pathlib import Path
import pytest
import pandas as pd
import numpy as np
import pyarrow as pa

from core.validators import is_identifier_column, is_ignorable_numeric_measure, classify_column_role
from core.file_loader import FileLoader
from core.metrics import MetricEngine, KPICard
from components.kpi_cards import build_kpi_card_html
from agents.profiling_agent import ProfilingAgent
from agents.analysis_agent import AnalysisAgent
from agents.chart_agent import ChartAgent
from agents.orchestrator import AgentOrchestrator


# -------------------------------------------------------------------------
# BUG 1 TESTS: KPI Cards HTML Safety and Rendering
# -------------------------------------------------------------------------
def test_kpi_cards_no_accidental_code_blocks():
    """Verify that KPI cards HTML does not have 4-space markdown indentations that turn into <pre><code>."""
    card = KPICard(
        title="Avg Price Lakh",
        value="14.85 Lakh",
        raw_value=14.85,
        explanation="Test explanation with special <characters> & quotes",
        calculation_method="MEAN(Price_Lakh)",
        delta="+5.2%",
        delta_raw=5.2,
        delta_label="2nd Half vs 1st Half",
        icon="trending-up"
    )

    card_html = build_kpi_card_html(card)

    # Must NOT have lines starting with 4 or more spaces (Markdown code block trigger)
    for line in card_html.split("\n"):
        assert not line.startswith("    "), f"Indented line detected which CommonMark renders as raw code: {line}"

    # Must safely escape HTML special chars in explanation and title
    assert "&lt;characters&gt;" in card_html
    assert "&amp; quotes" in card_html
    assert "<script>" not in card_html


def test_kpi_cards_neutral_delta_when_missing():
    """Verify missing delta renders neutral baseline indicator rather than fabricated percent."""
    card = KPICard(
        title="Total Records",
        value="25,000",
        raw_value=25000,
        explanation="Total number of evaluated records.",
        calculation_method="COUNT(rows)",
        delta=None,
        delta_raw=None,
        delta_label=None
    )

    card_html = build_kpi_card_html(card)
    assert "Baseline" in card_html
    assert "min-height: 145px" in card_html


# -------------------------------------------------------------------------
# BUG 2 TESTS: PyArrow Serialization Safety on Mixed Sample Values
# -------------------------------------------------------------------------
def test_pyarrow_serialization_mixed_sample_values():
    """Verify that heterogeneous sample values (strings, numbers, IDs like 'CAR106713')
    never cause PyArrow ArrowInvalid errors when displayed in a table."""
    raw_samples = [101.5, "CAR106713", None, 42, "N/A"]

    # FileLoader formats sample_values as clean strings
    formatted_samples = [str(x) if pd.notna(x) else "-" for x in raw_samples]
    sample_display_str = ", ".join(formatted_samples)

    schema_df = pd.DataFrame([
        {"column_name": "Sale_ID", "data_type": "string", "sample_values": sample_display_str},
        {"column_name": "Price_Lakh", "data_type": "float64", "sample_values": "12.5, 18.2, 9.4"}
    ])

    # Convert to Arrow Table (simulating Streamlit dataframe rendering)
    table = pa.Table.from_pandas(schema_df)
    assert table.num_rows == 2
    assert table.num_columns == 3


def test_file_loader_build_metadata_stringifies_samples():
    """Verify FileLoader._build_metadata creates stringified sample_values safe for PyArrow."""
    mixed_df = pd.DataFrame({
        "mixed_col": [1, "CAR106713", 3.14, "X99", None],
        "numeric_col": [10.0, 20.0, 30.0, 40.0, 50.0]
    })

    meta = FileLoader._build_metadata(
        mixed_df, filename="test.csv", file_size=1024, encoding="utf-8",
        sheet_name=None, duplicate_cols=[]
    )
    for col_info in meta["columns"]:
        assert isinstance(col_info["sample_values"], list)
        for s in col_info["sample_values"]:
            assert isinstance(s, str), f"Expected string sample value, got {type(s)}"


# -------------------------------------------------------------------------
# BUG 3 & 4 TESTS: Column Role Classification & ID Suppression in Charts
# -------------------------------------------------------------------------
def test_identifier_column_detection():
    """Verify that ID columns like Sale_ID, VIN, Customer_ID are accurately recognized."""
    sale_ids = pd.Series([f"CAR{100000 + i}" for i in range(100)])
    vins = pd.Series([f"1HGCR2F83HA{i:05d}" for i in range(100)])
    prices = pd.Series(np.random.uniform(5.0, 50.0, 100))
    brands = pd.Series(np.random.choice(["Maruti", "Hyundai", "Tata", "Mahindra"], 100))

    assert is_identifier_column(sale_ids, "Sale_ID", 100) is True
    assert is_identifier_column(vins, "VIN", 100) is True
    assert is_identifier_column(prices, "Price_Lakh", 100) is False
    assert is_identifier_column(brands, "Brand", 100) is False

    assert classify_column_role(sale_ids, "Sale_ID", 100) == "identifier"
    assert classify_column_role(brands, "Brand", 100) == "categorical_dimension"
    assert classify_column_role(prices, "Price_Lakh", 100) == "numeric_measure"


def test_chart_agent_strictly_excludes_identifiers():
    """Ensure ChartAgent never recommends charts with Sale_ID as category, color, or dimension."""
    df = pd.DataFrame({
        "Sale_ID": [f"SALE_{i}" for i in range(500)],
        "Brand": np.random.choice(["Toyota", "Ford", "BMW"], 500),
        "Price_Lakh": np.random.uniform(10, 80, 500),
        "Date": pd.date_range("2024-01-01", periods=500, freq="D")
    })

    meta = FileLoader._build_metadata(df, filename="test.csv", file_size=1024, encoding="utf-8", sheet_name=None, duplicate_cols=[])
    profile = ProfilingAgent(df, meta).run()
    analysis = AnalysisAgent(df, profile).run()
    charts = ChartAgent(df, profile, analysis).run()

    for chart in charts:
        cols_used = chart.get("columns", [])
        assert "Sale_ID" not in cols_used, f"Sale_ID used in chart {chart['title']}"
        assert "Sale_ID" not in chart.get("title", ""), f"Sale_ID leaked into chart title: {chart['title']}"


# -------------------------------------------------------------------------
# BUG 5 TESTS: Metric Calculations & Unit Formatting
# -------------------------------------------------------------------------
def test_non_additive_metric_uses_average_and_median():
    """Verify non-additive metrics like Price_Lakh don't generate misleading cumulative sums."""
    df = pd.DataFrame({
        "Sale_ID": [f"S{i}" for i in range(50)],
        "Brand": np.random.choice(["Audi", "BMW"], 50),
        "Price_Lakh": np.linspace(10.0, 50.0, 50)
    })

    kpis = MetricEngine.generate_kpis(df, primary_metric="Price_Lakh")
    titles = [k.title for k in kpis]

    assert not any(t == "Total Price Lakh" for t in titles), "Total sum should not be generated for unit price"
    assert any("Avg Price Lakh" in t for t in titles)
    assert any("Median Price Lakh" in t for t in titles)


def test_unit_formatting_detection():
    """Verify detection of Lakhs, Currency, Percentages."""
    p_pref, p_suff = MetricEngine.get_unit_formatting("Price_Lakh")
    assert p_suff == " Lakh"

    rev_pref, rev_suff = MetricEngine.get_unit_formatting("annual_revenue_usd")
    assert rev_pref == "$"

    pct_pref, pct_suff = MetricEngine.get_unit_formatting("discount_rate_pct")
    assert pct_suff == "%"


# -------------------------------------------------------------------------
# BUG 6 & 7 TESTS: Zero-Row Filter Safety & Session Cleanup
# -------------------------------------------------------------------------
def test_empty_dataset_kpi_and_chart_safety():
    """Verify that zero-record filtered DataFrames do not crash KPI or Chart engines."""
    empty_df = pd.DataFrame({
        "Sale_ID": pd.Series(dtype="str"),
        "Brand": pd.Series(dtype="str"),
        "Price_Lakh": pd.Series(dtype="float64")
    })

    kpis = MetricEngine.generate_kpis(empty_df, primary_metric="Price_Lakh")
    assert isinstance(kpis, list)
    assert len(kpis) == 0

    meta = FileLoader._build_metadata(empty_df, filename="test.csv", file_size=0, encoding="utf-8", sheet_name=None, duplicate_cols=[])
    profile = ProfilingAgent(empty_df, meta).run()
    analysis = AnalysisAgent(empty_df, profile).run()
    charts = ChartAgent(empty_df, profile, analysis).run()
    assert isinstance(charts, list)


# -------------------------------------------------------------------------
# PERFORMANCE BENCHMARK: 25,000-Row Car_Sales.csv Pipeline Execution
# -------------------------------------------------------------------------
def test_car_sales_benchmark_performance_under_10s():
    """Benchmark full autonomous pipeline on 25k records Car_Sales.csv. Must complete in < 10 seconds."""
    car_sales_path = Path(__file__).resolve().parent.parent / "sample_data" / "Car_Sales.csv"
    assert car_sales_path.exists(), "Car_Sales.csv sample dataset must exist for benchmark"

    start_time = time.time()

    loader = FileLoader()
    df, meta = loader.load_file(str(car_sales_path), filename="Car_Sales.csv")
    assert len(df) == 25000
    assert len(df.columns) == 21

    orchestrator = AgentOrchestrator()
    results = orchestrator.run_pipeline(df, meta)

    elapsed = time.time() - start_time

    # Verification of analytical accuracy & ID exclusion
    assert elapsed < 10.0, f"Pipeline took {elapsed:.2f}s, expected < 10.0s"
    assert "charts" in results
    assert len(results["charts"]) >= 3

    for chart in results["charts"]:
        cols_used = chart.get("columns", [])
        assert "Sale_ID" not in cols_used, f"Sale_ID leaked into chart columns: {chart['title']}"

    # Verify KPI cards
    assert "kpis" in results
    kpi_titles = [k["title"] for k in results["kpis"]]
    assert not any("Total Price Lakh" in t for t in kpi_titles)
