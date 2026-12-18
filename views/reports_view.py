"""
Reports and Exports View.
Generates publication-quality PDF executive reports, multi-sheet Excel workbooks,
and CSV exports with one click.
"""
from datetime import datetime
import streamlit as st
import pandas as pd

from agents.orchestrator import AgentOrchestrator
from core.export_manager import ExportManager
from utils.formatting import clean_column_name, format_number


def render_reports_view(orchestrator: AgentOrchestrator, is_dark: bool = True):
    """Render comprehensive report generation and data export hub."""
    if "active_df" not in st.session_state or "metadata" not in st.session_state:
        st.info("No active dataset loaded. Please upload or load a sample dataset first.")
        return

    active_df = st.session_state["active_df"]
    metadata = st.session_state["metadata"]

    # Ensure pipeline results exist
    if "pipeline_results" not in st.session_state:
        with st.spinner("🤖 Assembling analytical results for reporting..."):
            results = orchestrator.run_pipeline(active_df, metadata, is_dark=is_dark)
            st.session_state["pipeline_results"] = results

    results = st.session_state["pipeline_results"]
    quality = results["quality"]
    kpis = results["kpis"]
    insights = results["insights"]
    profile = results["profile"]
    stats_df = profile.get("descriptive_stats", pd.DataFrame())

    report_agent = orchestrator.get_report_agent(
        df=active_df,
        metadata=metadata,
        quality=quality,
        kpis=kpis,
        insights=insights,
        stats_df=stats_df
    )

    st.markdown("### 📑 Reports & Analytical Exports")
    st.write(
        "Generate executive-ready PDF briefs with complete narrative summaries and KPI tables, "
        "or download multi-sheet Excel workbooks containing raw data, descriptive statistics, and quality audits."
    )

    # Telemetry Snapshot
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Dataset Scope", f"{len(active_df):,} Rows")
    c2.metric("Attributes", f"{len(active_df.columns)} Columns")
    c3.metric("Data Quality Score", f"{quality.get('quality_score', 100.0)}/100")
    c4.metric("Computed KPIs", f"{len(kpis)}")

    st.divider()

    # Three Export Option Cards
    col_pdf, col_excel, col_csv = st.columns(3)

    # 1. Executive PDF Report
    with col_pdf:
        st.markdown(
            f"""
            <div style="background: {'#1E293B' if is_dark else '#F8FAFC'}; border: 1px solid rgba(148, 163, 184, 0.2); border-radius: 12px; padding: 20px; height: 100%;">
                <div style="font-size: 2rem; margin-bottom: 8px;">📄</div>
                <h4 style="margin: 0 0 6px 0; color: #3B82F6;">Executive PDF Report</h4>
                <p style="font-size: 0.85rem; color: #94A3B8; margin-bottom: 15px;">
                    Formatted PDF briefing for stakeholders. Includes executive summary, data quality indicators, KPI scorecards, and key analytical findings.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )
        with st.spinner("Compiling PDF document..."):
            try:
                pdf_bytes = report_agent.build_pdf_report()
                st.download_button(
                    label="📥 Download Executive PDF",
                    data=pdf_bytes,
                    file_name=f"Executive_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                    mime="application/pdf",
                    type="primary",
                    width="stretch",
                    key="dl_pdf_btn"
                )
            except Exception as e:
                st.error(f"Failed to generate PDF: {str(e)}")

    # 2. Multi-Sheet Excel Workbook
    with col_excel:
        st.markdown(
            f"""
            <div style="background: {'#1E293B' if is_dark else '#F8FAFC'}; border: 1px solid rgba(148, 163, 184, 0.2); border-radius: 12px; padding: 20px; height: 100%;">
                <div style="font-size: 2rem; margin-bottom: 8px;">📊</div>
                <h4 style="margin: 0 0 6px 0; color: #10B981;">Multi-Sheet Excel Workbook</h4>
                <p style="font-size: 0.85rem; color: #94A3B8; margin-bottom: 15px;">
                    Comprehensive workbook with styled tabs: Executive Summary, Schema & Quality, Descriptive Statistics, and active records.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )
        with st.spinner("Generating Excel workbook..."):
            try:
                excel_bytes = report_agent.build_excel_workbook()
                st.download_button(
                    label="📥 Download Excel Workbook",
                    data=excel_bytes,
                    file_name=f"Analytical_Workbook_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    width="stretch",
                    key="dl_excel_btn"
                )
            except Exception as e:
                st.error(f"Failed to generate Excel: {str(e)}")

    # 3. Cleaned CSV Extract
    with col_csv:
        st.markdown(
            f"""
            <div style="background: {'#1E293B' if is_dark else '#F8FAFC'}; border: 1px solid rgba(148, 163, 184, 0.2); border-radius: 12px; padding: 20px; height: 100%;">
                <div style="font-size: 2rem; margin-bottom: 8px;">💾</div>
                <h4 style="margin: 0 0 6px 0; color: #8B5CF6;">Active Dataset CSV Extract</h4>
                <p style="font-size: 0.85rem; color: #94A3B8; margin-bottom: 15px;">
                    Lightweight comma-separated data extract containing all transformed, cleaned, or filtered records in UTF-8 format.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )
        csv_bytes = report_agent.build_csv_extract()
        st.download_button(
            label="📥 Download CSV Extract",
            data=csv_bytes,
            file_name=f"Active_Data_{len(active_df)}_rows.csv",
            mime="text/csv",
            width="stretch",
            key="dl_csv_btn"
        )
