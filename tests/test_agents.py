"""
Integration tests for agents: Orchestrator, QuestionAgent, ChartAgent, InsightAgent.
"""
import pytest
import pandas as pd
from agents.orchestrator import AgentOrchestrator
from agents.question_agent import QuestionAgent


@pytest.fixture
def sales_df():
    return pd.DataFrame({
        "order_date": pd.date_range("2024-01-01", periods=20, freq="D"),
        "category": ["Tech", "Furniture", "Tech", "Supplies"] * 5,
        "revenue": [100.0, 250.0, 300.0, 50.0] * 5,
        "profit": [20.0, 40.0, 75.0, 10.0] * 5,
        "customer_id": [f"C-{i}" for i in range(20)]
    })


def test_agent_orchestrator_pipeline(sales_df):
    meta = {
        "filename": "test_sales.csv",
        "file_size_formatted": "12 KB",
        "row_count": len(sales_df),
        "col_count": len(sales_df.columns),
        "memory_usage_formatted": "5 KB",
        "missing_percentage": 0.0,
        "columns": [],
        "column_types": {
            "numeric": ["revenue", "profit"],
            "categorical": ["category"],
            "datetime": ["order_date"],
            "boolean": [],
            "text": ["customer_id"]
        }
    }

    orchestrator = AgentOrchestrator()
    results = orchestrator.run_pipeline(sales_df, meta)

    assert "profile" in results
    assert "quality" in results
    assert "analysis" in results
    assert "kpis" in results
    assert len(results["kpis"]) >= 4
    assert len(results["charts"]) >= 2
    assert "executive_summary" in results["insights"]
    assert len(results["pipeline_logs"]) >= 5


def test_question_agent_intent_execution(sales_df):
    profile = {
        "numeric_columns": ["revenue", "profit"],
        "categorical_columns": ["category"],
        "datetime_columns": ["order_date"]
    }
    q_agent = QuestionAgent(sales_df, profile)

    # Question 1: Highest
    r1 = q_agent.answer_question("Which category has the highest revenue?")
    assert r1["intent"] == "HIGHEST"
    assert "Tech" in r1["answer_text"] or "category" in r1["answer_text"]
    assert r1["figure"] is not None

    # Question 2: Trend
    r2 = q_agent.answer_question("Show the trend over time")
    assert r2["intent"] == "TREND"
    assert r2["figure"] is not None

    # Question 3: Missing
    r3 = q_agent.answer_question("Which records contain missing values?")
    assert r3["intent"] == "MISSING"
    assert "0 missing" in r3["answer_text"]

    # Question 4: Outliers
    r4 = q_agent.answer_question("Are there any outliers in revenue?")
    assert r4["intent"] == "OUTLIERS"
