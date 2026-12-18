"""
Upload and Dataset Ingestion View.
Supports drag-and-drop CSV/Excel files, sheet selection, encoding checks,
1-click sample dataset loading, structural preview, and agent pipeline launch.
"""
from pathlib import Path
import io
import streamlit as st
import pandas as pd

from config.settings import settings
from core.file_loader import FileLoader
from core.validators import ValidationError
from agents.orchestrator import AgentOrchestrator
from utils.formatting import clean_column_name, format_bytes

SAMPLE_DATA_DIR = Path(__file__).resolve().parent.parent / "sample_data"

SAMPLE_DATASETS = {
    "Car Sales (25k Records)": {
        "file": "Car_Sales.csv",
        "desc": "25,000 automobile transactions with 21 columns including Sale_ID, Brand, Model, Price_Lakh, Date, and Ratings."
    },
    "Sales Transactions": {
        "file": "sales_transactions.csv",
        "desc": "E-Commerce orders with dates, revenue, profit, quantities, discounts, and regional segments."
    },
    "Employee Records": {
        "file": "employee_records.csv",
        "desc": "HR workforce data with salaries, departments, experience, performance, and join dates."
    },
    "Healthcare Clinic": {
        "file": "healthcare_clinic.csv",
        "desc": "Hospital operations tracking appointment times, waiting minutes, patient age, triage."
    },
    "Dirty Marketing Leads": {
        "file": "dirty_marketing_leads.csv",
        "desc": "Marketing funnel with missing values, duplicate rows, outliers, and inconsistent casing."
    },
    "Numeric Sensor Telemetry": {
        "file": "numeric_sensor_metrics.csv",
        "desc": "Purely numeric IoT sensor feeds measuring temperature, vibration, voltage, and cycles."
    },
    "Customer Feedback": {
        "file": "customer_feedback_categorical.csv",
        "desc": "Purely categorical customer surveys tracking sentiment, channels, reasons, and status."
    },
    "Complex Telemetry (Unusual Names)": {
        "file": "complex_telemetry_unusual_names.csv",
        "desc": "Dataset with obscure synthetic column names (col_zeta_99, psi_metric) and zero business hints."
    }
}


def _clear_dataset_session_state():
    """Clear all prior dataset filters, overrides, and results to prevent leakage."""
    keys_to_clear = [k for k in st.session_state.keys() if k.startswith("flt_") or k in [
        "raw_df", "active_df", "metadata", "cleaning_history",
        "cleaning_preview", "pipeline_results", "qa_history", "chat_messages",
        "override_primary_metric", "override_target_date",
        "custom_visualizations", "cross_filter", "active_filters"
    ]]
    for k in keys_to_clear:
        del st.session_state[k]


def render_upload_view(orchestrator: AgentOrchestrator, is_dark: bool = True):
    """Render file upload and ingestion studio."""
    st.markdown("### 📥 Ingest Dataset & Initiate Autonomous Analysis")
    st.write(
        "Upload your tabular dataset in CSV or Excel format, or load one of the diverse curated sample "
        "datasets below to experience the autonomous analytics workflow."
    )

    tab_upload, tab_samples = st.tabs(["📤 Upload Your File", "🧪 Load Curated Sample Datasets"])

    # ---------------- TAB 1: UPLOAD YOUR OWN FILE ----------------
    with tab_upload:
        uploaded_file = st.file_uploader(
            "Choose a CSV or Excel file (drag & drop supported)",
            type=["csv", "xlsx", "xls"],
            help="Maximum supported file size: 100 MB."
        )

        if uploaded_file is not None:
            filename = uploaded_file.name
            file_bytes = uploaded_file.getvalue()

            # Check if Excel and has multiple sheets
            selected_sheet = None
            if Path(filename).suffix.lower() in [".xlsx", ".xls"]:
                try:
                    sheets = FileLoader.get_excel_sheets(file_bytes, filename)
                    if len(sheets) > 1:
                        selected_sheet = st.selectbox("Select Excel Worksheet", options=sheets, key="excel_sheet_selector")
                    elif len(sheets) == 1:
                        selected_sheet = sheets[0]
                except Exception as e:
                    st.warning(f"Could not inspect Excel sheets: {e}")

            if st.button("Inspect & Profile File", key="inspect_uploaded_btn", type="primary", width="stretch"):
                with st.spinner("Parsing and profiling dataset..."):
                    try:
                        df, meta = FileLoader.load_file(file_bytes, filename, sheet_name=selected_sheet)
                        _clear_dataset_session_state()
                        st.session_state["raw_df"] = df.copy()
                        st.session_state["active_df"] = df.copy()
                        st.session_state["metadata"] = meta
                        st.session_state["cleaning_history"] = []
                        st.success(f"Successfully loaded '{filename}' with {len(df):,} rows and {len(df.columns)} columns!")
                        st.rerun()
                    except ValidationError as ve:
                        st.error(f"Validation Error: {str(ve)}")
                    except Exception as e:
                        st.error(f"Failed to process file: {str(e)}")

    # ---------------- TAB 2: SAMPLE DATASETS ----------------
    with tab_samples:
        st.markdown("##### Select a pre-built benchmark dataset for instant testing:")
        cols = st.columns(2)
        for idx, (name, info) in enumerate(SAMPLE_DATASETS.items()):
            col = cols[idx % 2]
            with col:
                st.markdown(f"**{name}**")
                st.caption(info["desc"])
                if st.button(f"Load {name}", key=f"load_sample_{idx}", width="stretch"):
                    sample_path = SAMPLE_DATA_DIR / info["file"]
                    if sample_path.exists():
                        with st.spinner(f"Loading '{name}'..."):
                            df, meta = FileLoader.load_file(sample_path, info["file"])
                            _clear_dataset_session_state()
                            st.session_state["raw_df"] = df.copy()
                            st.session_state["active_df"] = df.copy()
                            st.session_state["metadata"] = meta
                            st.session_state["cleaning_history"] = []
                            st.success(f"Loaded '{name}' successfully!")
                            st.rerun()
                    else:
                        st.error(f"Sample file not found at: {sample_path}")
                st.write("")

    # ---------------- LOADED DATASET PREVIEW & LAUNCH ----------------
    if "active_df" in st.session_state and "metadata" in st.session_state:
        df = st.session_state["active_df"]
        meta = st.session_state["metadata"]

        st.divider()
        st.markdown("### 📋 Dataset Ingestion Preview & Verification")

        # 4 Metric summary chips
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Rows", f"{meta['row_count']:,}")
        m2.metric("Total Columns", f"{meta['col_count']}")
        m3.metric("Memory Footprint", meta["memory_usage_formatted"])
        m4.metric("Missing Cell Rate", f"{meta['missing_percentage']}%")

        if meta.get("duplicate_columns_fixed"):
            st.warning(f"Note: Duplicate columns detected and auto-disambiguated: {', '.join(meta['duplicate_columns_fixed'])}")

        # Data preview
        with st.expander("🔍 Preview First 15 Records", expanded=True):
            st.dataframe(df.head(15), width="stretch")

        # Inferred Column Schema Table
        with st.expander("📊 Column Roles & Inferred Data Types", expanded=False):
            col_df = pd.DataFrame(meta["columns"]).copy()
            if "sample_values" in col_df.columns:
                col_df["sample_values"] = col_df["sample_values"].apply(
                    lambda v: ", ".join(str(x) for x in v) if isinstance(v, (list, tuple)) else str(v if pd.notna(v) else "—")
                )
            st.dataframe(
                col_df[["name", "role", "dtype", "unique_count", "missing_count", "missing_pct", "sample_values"]],
                width="stretch"
            )

        # Target Column Disambiguation Selector
        st.markdown("##### 🎯 Analytical Focus Tuning")
        st.caption("The agent automatically selects optimal metrics, but you can override them here if desired:")
        num_candidates = meta["column_types"]["numeric"]
        date_candidates = meta["column_types"]["datetime"]

        c_tune1, c_tune2 = st.columns(2)
        override_metric = None
        override_date = None

        with c_tune1:
            if num_candidates:
                override_metric = st.selectbox(
                    "Primary Numeric Measure (for Totals, Averages, KPIs)",
                    options=num_candidates,
                    index=0,
                    key="ingest_select_metric"
                )
            else:
                st.info("No numeric columns detected. Categorical statistical modes will be used.")

        with c_tune2:
            if date_candidates:
                override_date = st.selectbox(
                    "Target Date / Chronological Dimension",
                    options=date_candidates,
                    index=0,
                    key="ingest_select_date"
                )
            else:
                st.caption("No datetime column detected. Time-series trend analysis will be bypassed safely.")

        st.markdown("")
        # Launch Autonomous Pipeline Button
        if st.button("🚀 Launch Autonomous Analysis Agent", type="primary", width="stretch", key="launch_pipeline_btn"):
            with st.spinner("🤖 Autonomous Multi-Agent Pipeline executing... (Profiling, Quality, Analytics, KPIs, Visuals, Insights)"):
                results = orchestrator.run_pipeline(
                    df=df,
                    metadata=meta,
                    primary_metric=override_metric,
                    target_date=override_date,
                    is_dark=is_dark
                )
                st.session_state["pipeline_results"] = results
                st.session_state["override_primary_metric"] = override_metric
                st.session_state["override_target_date"] = override_date
                st.session_state["active_nav"] = "📊 Executive Dashboard"
                st.rerun()
