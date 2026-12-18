"""
End-to-end verification against all 7 benchmark datasets.
Verifies that the autonomous multi-agent pipeline succeeds on every dataset type
without assuming specific column names or failing on missing/duplicate data.
"""
from pathlib import Path
import pytest
from core.file_loader import FileLoader
from agents.orchestrator import AgentOrchestrator

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"

SAMPLE_FILES = [
    "sales_transactions.csv",
    "employee_records.csv",
    "healthcare_clinic.csv",
    "dirty_marketing_leads.csv",
    "numeric_sensor_metrics.csv",
    "customer_feedback_categorical.csv",
    "complex_telemetry_unusual_names.csv"
]


@pytest.mark.parametrize("filename", SAMPLE_FILES)
def test_pipeline_on_benchmark_datasets(filename):
    file_path = SAMPLE_DIR / filename
    assert file_path.exists(), f"Benchmark file {filename} does not exist"

    # 1. File loading & type inference
    df, meta = FileLoader.load_file(file_path, filename)
    assert not df.empty
    assert meta["row_count"] > 0
    assert meta["col_count"] > 0

    # 2. End-to-end multi-agent orchestration
    orchestrator = AgentOrchestrator()
    results = orchestrator.run_pipeline(df, meta)

    # 3. Assertions on generated outputs
    assert "profile" in results
    assert "quality" in results
    assert "kpis" in results
    assert "charts" in results
    assert "insights" in results

    # KPIs must exist and be valid
    kpis = results["kpis"]
    assert len(kpis) >= 2, f"Expected at least 2 KPIs for {filename}, got {len(kpis)}"
    for k in kpis:
        assert k["title"] != ""
        assert k["value"] != ""
        assert k["calculation_method"] != ""

    # Executive summary must exist
    summary = results["insights"]["executive_summary"]
    assert len(summary) > 20
    assert str(meta["row_count"]) in summary or "record" in summary.lower()
