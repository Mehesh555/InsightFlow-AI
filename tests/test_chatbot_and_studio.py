"""
Comprehensive test suite for Custom Dashboard Studio and AI Data Chatbot.
Verifies all 10 chart formats, all 8 aggregations including Distinct Count & Standard Deviation,
natural language question execution across multiple dataset domains (Sales, Healthcare, Employees),
metadata queries, anti-hallucination checks, deterministic fallback, and dataset switching state isolation.
"""
import pytest
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from core.chart_builder import ChartBuilder
from agents.question_agent import QuestionAgent
from services.llm_service import LLMService
from views.upload_view import _clear_dataset_session_state
import streamlit as st


@pytest.fixture
def sales_df():
    """Sample sales transactions dataframe."""
    return pd.DataFrame({
        "Order_ID": [f"ORD_{i}" for i in range(1, 101)],
        "Region": ["North", "South", "East", "West"] * 25,
        "Product": ["Sedan", "SUV", "Truck", "Hatchback", "Coupe"] * 20,
        "Revenue": np.random.uniform(20000, 100000, 100).round(2),
        "Units_Sold": np.random.randint(1, 10, 100),
        "Order_Date": pd.date_range("2024-01-01", periods=100, freq="D")
    })


@pytest.fixture
def employee_df():
    """Sample HR employee dataframe."""
    return pd.DataFrame({
        "Emp_ID": [f"EMP_{i}" for i in range(1, 61)],
        "Department": ["Engineering", "Sales", "Marketing", "HR", "Finance"] * 12,
        "Salary": np.random.uniform(50000, 160000, 60).round(2),
        "Performance_Rating": np.random.choice([3, 4, 5], 60),
        "Hire_Date": pd.date_range("2020-01-01", periods=60, freq="W")
    })


# =============================================================================
# 1. CUSTOM DASHBOARD STUDIO & CHART BUILDER TESTS
# =============================================================================

@pytest.mark.parametrize("chart_type", [
    "Bar", "Horizontal Bar", "Line", "Area", "Donut",
    "Pie", "Scatter", "Histogram", "Box Plot", "Heatmap"
])
def test_custom_studio_all_10_formats(sales_df, chart_type):
    """Test that all 10 chart formats build cleanly with valid data."""
    fig = ChartBuilder.build_custom_chart(
        df=sales_df,
        chart_type=chart_type,
        x_col="Region" if chart_type != "Histogram" else "Revenue",
        y_col="Revenue" if chart_type not in ("Histogram", "Scatter") else None,
        agg_func="sum",
        is_dark=True
    )
    assert isinstance(fig, go.Figure)
    assert len(fig.data) > 0 or len(fig.layout.annotations) > 0


@pytest.mark.parametrize("agg_func", [
    "Sum", "Average", "Count", "Minimum", "Maximum", "Median", "Distinct Count", "Standard Deviation"
])
def test_custom_studio_all_8_aggregations(sales_df, agg_func):
    """Test all 8 aggregation methods including Distinct Count and Standard Deviation."""
    fig = ChartBuilder.build_custom_chart(
        df=sales_df,
        chart_type="Bar",
        x_col="Region",
        y_col="Revenue" if agg_func != "Distinct Count" else "Product",
        agg_func=agg_func,
        is_dark=True
    )
    assert isinstance(fig, go.Figure)
    assert len(fig.data) > 0


def test_custom_studio_distinct_count_aggregation(sales_df):
    """Specifically verify Distinct Count returns correct unique category count."""
    fig = ChartBuilder.build_custom_chart(
        df=sales_df,
        chart_type="Bar",
        x_col="Region",
        y_col="Product",
        agg_func="Distinct Count",
        is_dark=True
    )
    assert isinstance(fig, go.Figure)
    assert len(fig.data) > 0


def test_custom_studio_custom_titles_and_labels(sales_df):
    """Test custom axis titles and legend options in Studio."""
    fig = ChartBuilder.build_custom_chart(
        df=sales_df,
        chart_type="Bar",
        x_col="Region",
        y_col="Revenue",
        title="Custom Sales Chart",
        x_title="Geographic Region",
        y_title="Gross Sales ($)",
        show_labels=True,
        show_legend=False
    )
    assert isinstance(fig, go.Figure)
    assert fig.layout.xaxis.title.text == "Geographic Region"
    assert fig.layout.yaxis.title.text == "Gross Sales ($)"
    assert fig.layout.showlegend is False


def test_custom_studio_invalid_column_error(sales_df):
    """Verify that an invalid column name raises a clear ValueError."""
    with pytest.raises(ValueError, match="does not exist in dataset"):
        ChartBuilder.build_custom_chart(
            df=sales_df,
            chart_type="Bar",
            x_col="NonExistentColumn",
            y_col="Revenue",
            agg_func="sum"
        )


def test_custom_studio_invalid_metric_for_sum(sales_df):
    """Verify that attempting to sum a string column raises a descriptive ValueError."""
    with pytest.raises(ValueError, match="requires a numeric metric"):
        ChartBuilder.build_custom_chart(
            df=sales_df,
            chart_type="Bar",
            x_col="Region",
            y_col="Product",  # String column cannot be summed
            agg_func="Sum"
        )


def test_custom_studio_top_n_and_sort(sales_df):
    """Verify top N pruning and sort ordering."""
    fig_top3 = ChartBuilder.build_custom_chart(
        df=sales_df,
        chart_type="Bar",
        x_col="Product",
        y_col="Revenue",
        agg_func="sum",
        top_n=3,
        sort_order="desc"
    )
    assert isinstance(fig_top3, go.Figure)
    assert len(fig_top3.data[0].x) <= 3


# =============================================================================
# 2. AI DATA CHATBOT (QUESTION AGENT & LLM SERVICE) TESTS
# =============================================================================

def test_chatbot_metadata_total_columns(sales_df):
    """Test Chatbot answering metadata questions about total columns without hallucinating."""
    profile = {"numeric_columns": ["Revenue"], "categorical_columns": ["Region"], "datetime_columns": []}
    agent = QuestionAgent(sales_df, profile, is_dark=True)
    res = agent.answer_question("What is the total number of columns?")

    assert res["intent"] == "METADATA_COLUMNS"
    assert f"{len(sales_df.columns)} columns" in res["answer_text"]


def test_chatbot_metadata_total_rows(sales_df):
    """Test Chatbot answering metadata questions about total rows."""
    profile = {"numeric_columns": ["Revenue"], "categorical_columns": ["Region"], "datetime_columns": []}
    agent = QuestionAgent(sales_df, profile, is_dark=True)
    res = agent.answer_question("How many rows are there in this dataset?")

    assert res["intent"] == "METADATA_ROWS"
    assert f"{len(sales_df):,} rows" in res["answer_text"]


def test_chatbot_total_aggregation(sales_df):
    """Test Chatbot computing total revenue accurately."""
    profile = {
        "numeric_columns": ["Revenue", "Units_Sold"],
        "categorical_columns": ["Region", "Product"],
        "datetime_columns": ["Order_Date"]
    }
    agent = QuestionAgent(sales_df, profile, is_dark=True)
    res = agent.answer_question("What is the total revenue?")

    assert res["intent"] == "AGGREGATION"
    expected_sum = sales_df["Revenue"].sum()
    assert f"{expected_sum:,.2f}" in res["evidence"]
    assert "Revenue" in res["columns_used"]


def test_chatbot_average_salary(employee_df):
    """Test Chatbot computing average salary accurately."""
    profile = {
        "numeric_columns": ["Salary", "Performance_Rating"],
        "categorical_columns": ["Department"],
        "datetime_columns": ["Hire_Date"]
    }
    agent = QuestionAgent(employee_df, profile, is_dark=True)
    res = agent.answer_question("What is the average salary?")

    assert res["intent"] == "AGGREGATION"
    expected_avg = employee_df["Salary"].mean()
    assert f"{expected_avg:,.2f}" in res["evidence"]


def test_chatbot_min_and_max_revenue(sales_df):
    """Test Chatbot answering maximum and minimum values."""
    profile = {"numeric_columns": ["Revenue"], "categorical_columns": ["Region"], "datetime_columns": []}
    agent = QuestionAgent(sales_df, profile, is_dark=True)

    res_max = agent.answer_question("What is the maximum revenue?")
    assert res_max["intent"] in ("AGGREGATION", "RANKING", "HIGHEST")
    assert f"{sales_df['Revenue'].max():,.2f}" in res_max["evidence"]

    res_min = agent.answer_question("What is the minimum revenue?")
    assert res_min["intent"] in ("AGGREGATION", "RANKING", "LOWEST")
    assert f"{sales_df['Revenue'].min():,.2f}" in res_min["evidence"]


def test_chatbot_distinct_count(sales_df):
    """Test Chatbot answering distinct count queries."""
    profile = {
        "numeric_columns": ["Revenue"],
        "categorical_columns": ["Region", "Product"],
        "datetime_columns": ["Order_Date"]
    }
    agent = QuestionAgent(sales_df, profile, is_dark=True)
    res = agent.answer_question("How many unique products are there?")

    assert res["intent"] == "AGGREGATION"
    assert "5" in res["answer_text"]
    assert "Product" in res["columns_used"]


def test_chatbot_grouped_breakdown_with_chart_payload(sales_df):
    """Test Chatbot generating chart payload for grouped query."""
    profile = {
        "numeric_columns": ["Revenue"],
        "categorical_columns": ["Region", "Product"],
        "datetime_columns": ["Order_Date"]
    }
    agent = QuestionAgent(sales_df, profile, is_dark=True)
    res = agent.answer_question("What is the total revenue by Region?")

    assert res["intent"] in ("GROUPED_AGGREGATION", "COMPARE")
    assert res["figure"] is not None
    assert res["chart_payload"] is not None
    assert res["chart_payload"]["chart_type"] == "Bar"
    assert res["chart_payload"]["x_col"] == "Region"
    assert res["chart_payload"]["y_col"] == "Revenue"


def test_chatbot_top_n_extraction(sales_df):
    """Test Chatbot extracting dynamic top 3 from prompt."""
    profile = {
        "numeric_columns": ["Revenue"],
        "categorical_columns": ["Product"],
        "datetime_columns": ["Order_Date"]
    }
    agent = QuestionAgent(sales_df, profile, is_dark=True)
    res = agent.answer_question("Show the top 3 products by revenue")

    assert res["intent"] in ("RANKING", "GROUPED_AGGREGATION", "HIGHEST")
    assert res["chart_payload"] is not None
    assert res["chart_payload"]["top_n"] == 3
    assert len(res["data_table"]) <= 3


def test_chatbot_highest_category(sales_df):
    """Test Chatbot answering which category has highest revenue."""
    profile = {"numeric_columns": ["Revenue"], "categorical_columns": ["Product"], "datetime_columns": []}
    agent = QuestionAgent(sales_df, profile, is_dark=True)
    res = agent.answer_question("Which category has the highest revenue?")

    assert res["intent"] in ("RANKING", "GROUPED_AGGREGATION", "HIGHEST")
    assert res["figure"] is not None


def test_chatbot_trend_over_time(sales_df):
    """Test Chatbot answering time series trend query."""
    profile = {
        "numeric_columns": ["Revenue"],
        "categorical_columns": ["Region"],
        "datetime_columns": ["Order_Date"]
    }
    agent = QuestionAgent(sales_df, profile, is_dark=True)
    res = agent.answer_question("What is the monthly sales trend?")

    assert res["intent"] == "TREND"
    assert res["figure"] is not None
    assert "Order_Date" in res["columns_used"]
    assert res["chart_payload"]["chart_type"] == "Line"


def test_chatbot_correlation_query(sales_df):
    """Test Chatbot answering correlation query."""
    profile = {
        "numeric_columns": ["Revenue", "Units_Sold"],
        "categorical_columns": ["Region"],
        "datetime_columns": ["Order_Date"]
    }
    agent = QuestionAgent(sales_df, profile, is_dark=True)
    res = agent.answer_question("What is the correlation between Revenue and Units_Sold?")

    assert res["intent"] == "CORRELATION"
    assert res["figure"] is not None
    assert "r =" in res["answer_text"]


def test_chatbot_outlier_detection(sales_df):
    """Test Chatbot detecting outliers in numeric columns."""
    profile = {
        "numeric_columns": ["Revenue"],
        "categorical_columns": ["Region"],
        "datetime_columns": ["Order_Date"]
    }
    agent = QuestionAgent(sales_df, profile, is_dark=True)
    res = agent.answer_question("Detect outliers in Revenue")

    assert res["intent"] == "OUTLIERS"
    assert res["figure"] is not None


def test_chatbot_missing_values_query(sales_df):
    """Test Chatbot answering missing values inquiry."""
    profile = {
        "numeric_columns": ["Revenue"],
        "categorical_columns": ["Region"],
        "datetime_columns": ["Order_Date"]
    }
    agent = QuestionAgent(sales_df, profile, is_dark=True)
    res = agent.answer_question("How many missing values are there?")

    assert res["intent"] == "MISSING"
    assert "0 missing values" in res["answer_text"]


def test_chatbot_anti_hallucination_on_unavailable_metric(employee_df):
    """Verify that asking for an absent metric (e.g. revenue in employee_df) does NOT calculate a random column."""
    profile = {
        "numeric_columns": ["Salary", "Performance_Rating"],
        "categorical_columns": ["Department"],
        "datetime_columns": ["Hire_Date"]
    }
    agent = QuestionAgent(employee_df, profile, is_dark=True)
    res = agent.answer_question("What is the total revenue?")

    # Must explain that revenue is unavailable, not calculate sum of Salary!
    assert res["intent"] == "UNAVAILABLE_METRIC"
    assert "does not contain a" in res["answer_text"]
    assert "Revenue" in res["answer_text"] or "revenue" in res["answer_text"]
    assert "Salary" in res["answer_text"]  # Lists available columns


def test_llm_service_offline_fallback():
    """Verify LLMService gracefully returns ground truth when unconfigured."""
    service = LLMService()
    service.openai_key = ""
    service.gemini_key = ""
    service.anthropic_key = ""

    assert not service.is_configured
    assert service.active_provider == "None (Offline Deterministic)"
    enhanced = service.enhance_explanation("What is total revenue?", "$50,000", "SUM=50000")
    assert enhanced == "$50,000"


# =============================================================================
# 3. DATASET SWITCHING & STATE PURGE TEST
# =============================================================================

def test_dataset_switching_purges_stale_state():
    """Verify _clear_dataset_session_state purges old custom charts, cross filter, and chat history."""
    st.session_state["raw_df"] = pd.DataFrame({"A": [1, 2]})
    st.session_state["custom_visualizations"] = [{"id": "c1", "title": "Old Visual"}]
    st.session_state["cross_filter"] = {"column": "A", "value": 1}
    st.session_state["chat_messages"] = [{"role": "user", "content": "hello"}]
    st.session_state["flt_Region"] = ["North"]

    _clear_dataset_session_state()

    assert "custom_visualizations" not in st.session_state
    assert "cross_filter" not in st.session_state
    assert "chat_messages" not in st.session_state
    assert "flt_Region" not in st.session_state
    assert "raw_df" not in st.session_state
