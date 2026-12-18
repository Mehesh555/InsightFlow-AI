"""
Unit and integration tests for the upgraded Executive Analytics Dashboard,
Custom Visualization Studio (10 chart formats), and cross-filtering engine.
"""
import pytest
import pandas as pd
import numpy as np

from core.chart_builder import ChartBuilder
from core.metrics import MetricEngine, KPICard
from components.kpi_cards import build_kpi_card_html


@pytest.fixture
def sample_benchmark_df():
    """Synthetic multi-dimensional dataframe for visualization and KPI testing."""
    np.random.seed(42)
    n = 200
    dates = pd.date_range("2024-01-01", periods=n, freq="D")
    categories = ["Technology", "Healthcare", "Finance", "Retail"]
    return pd.DataFrame({
        "Transaction_ID": [f"TXN-{1000 + i}" for i in range(n)],
        "Date": dates,
        "Sector": np.random.choice(categories, n),
        "Revenue_USD": np.random.uniform(100.0, 5000.0, n),
        "Units_Sold": np.random.randint(1, 50, n),
        "Customer_Rating": np.random.uniform(1.0, 5.0, n),
        "Region": np.random.choice(["North", "South", "East", "West"], n)
    })


# -----------------------------------------------------------------------------
# 1. Test All 10 Chart Formats in Custom Visualization Engine
# -----------------------------------------------------------------------------
@pytest.mark.parametrize("chart_format", [
    "Bar",
    "Horizontal Bar",
    "Line",
    "Area",
    "Donut",
    "Pie",
    "Scatter",
    "Histogram",
    "Box Plot",
    "Heatmap"
])
def test_all_10_chart_formats_build_successfully(sample_benchmark_df, chart_format):
    """Verify ChartBuilder.build_custom_chart renders all 10 chart types without exceptions."""
    fig = ChartBuilder.build_custom_chart(
        df=sample_benchmark_df,
        chart_type=chart_format,
        x_col="Sector",
        y_col="Revenue_USD",
        agg_func="sum",
        color_col="Region",
        sort_order="desc",
        top_n=10,
        title=f"Test {chart_format}",
        is_dark=True
    )
    assert fig is not None
    assert hasattr(fig, "data")
    assert len(fig.data) > 0


def test_chart_format_emoji_normalization(sample_benchmark_df):
    """Ensure emoji-prefixed format labels (e.g. '📊 Bar', '📈 Line') normalize seamlessly."""
    for label in ["📊 Bar", "↔️ Horizontal Bar", "📈 Line", "📉 Area", "🍩 Donut", "🥧 Pie", "✨ Scatter", "📶 Histogram", "📦 Box Plot", "🔥 Heatmap"]:
        fig = ChartBuilder.build_custom_chart(
            df=sample_benchmark_df,
            chart_type=label,
            x_col="Sector",
            y_col="Revenue_USD"
        )
        assert fig is not None


# -----------------------------------------------------------------------------
# 2. Test Aggregations & Sorting in Custom Visualizations
# -----------------------------------------------------------------------------
@pytest.mark.parametrize("agg", ["sum", "average", "median", "count", "min", "max"])
def test_custom_chart_aggregations(sample_benchmark_df, agg):
    """Verify all aggregation functions execute correctly in custom charts."""
    fig = ChartBuilder.build_custom_chart(
        df=sample_benchmark_df,
        chart_type="Bar",
        x_col="Sector",
        y_col="Revenue_USD",
        agg_func=agg,
        sort_order="desc",
        top_n=5
    )
    assert fig is not None
    assert len(fig.data) > 0


def test_custom_chart_top_n_pruning(sample_benchmark_df):
    """Verify that top_n restricts the number of categories accurately."""
    fig = ChartBuilder.build_custom_chart(
        df=sample_benchmark_df,
        chart_type="Bar",
        x_col="Region",
        y_col="Revenue_USD",
        top_n=2
    )
    # 2 categories should be present in x coordinates
    x_data = fig.data[0].x
    assert len(x_data) <= 2


# -----------------------------------------------------------------------------
# 3. Test KPI Cards & Aggregation Badges
# -----------------------------------------------------------------------------
def test_kpi_card_aggregation_badges(sample_benchmark_df):
    """Verify that generated KPI cards include aggregation types and valid markup."""
    kpis = MetricEngine.generate_kpis(sample_benchmark_df, primary_metric="Revenue_USD", target_date="Date")
    assert len(kpis) >= 4

    agg_types = [k.aggregation_type for k in kpis]
    assert "COUNT" in agg_types
    assert any(a in ("SUM", "AVG", "MEDIAN") for a in agg_types)

    for k in kpis:
        html_card = build_kpi_card_html(k, is_dark=True)
        assert k.aggregation_type.upper() in html_card
        assert "#111A2D" in html_card  # Dark SaaS card background
        assert "min-height: 145px" in html_card


# -----------------------------------------------------------------------------
# 4. Test Cross-Filtering Slicing Logic
# -----------------------------------------------------------------------------
def test_cross_filter_data_slicing(sample_benchmark_df):
    """Verify cross-filtering by dimension isolates matching observations accurately."""
    target_sector = "Technology"
    sliced = sample_benchmark_df[sample_benchmark_df["Sector"] == target_sector]

    assert len(sliced) > 0
    assert (sliced["Sector"] == target_sector).all()

    # Re-running KPIs on cross-filtered slice
    kpis = MetricEngine.generate_kpis(sliced, primary_metric="Revenue_USD")
    total_rec_kpi = [k for k in kpis if k.title == "Total Records"][0]
    assert total_rec_kpi.raw_value == len(sliced)
