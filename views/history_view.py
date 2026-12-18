"""
Analysis History & Agent Telemetry View.
Displays pipeline logs, historical execution timings, transformations applied,
and session timeline.
"""
from datetime import datetime
import streamlit as st
import pandas as pd


def render_history_view(is_dark: bool = True):
    """Render Analysis History and Audit Log."""
    card_bg = "#111A2D" if is_dark else "#FFFFFF"
    border_color = "#202B42" if is_dark else "rgba(148, 163, 184, 0.3)"

    st.markdown("### 📜 Analysis History & Agent Telemetry")
    st.markdown(
        "<p style='color: #94A3B8; font-size: 0.95rem; margin-top: -8px; margin-bottom: 20px;'>"
        "Review autonomous agent pipeline runs, stage execution durations, and session transformation logs."
        "</p>",
        unsafe_allow_html=True
    )

    if "pipeline_results" not in st.session_state:
        st.info("No active pipeline execution records found. Ingest a dataset to review agent logs.")
        return

    results = st.session_state["pipeline_results"]
    pipeline_logs = results.get("pipeline_logs", [])
    total_duration = results.get("total_duration_sec", 0.0)

    # Telemetry Header
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Total Pipeline Execution", f"{total_duration:.2f}s")
    with c2:
        st.metric("Coordinated Agent Stages", len(pipeline_logs))
    with c3:
        st.metric("Grounded Findings", len(results.get("insights", {}).get("key_findings", [])))

    st.markdown("#### 🤖 Agent Execution Timeline")
    if pipeline_logs:
        log_df = pd.DataFrame(pipeline_logs)
        st.dataframe(log_df, width="stretch")
    else:
        st.caption("No stage logs available.")

    st.divider()

    # Data Cleaning History
    st.markdown("#### 🧹 Data Quality Transformations Audit")
    cleaning_hist = st.session_state.get("cleaning_history", [])
    if cleaning_hist:
        for idx, item in enumerate(cleaning_hist):
            st.markdown(
                f"""
                <div style="background: {card_bg}; border: 1px solid {border_color}; border-radius: 8px; padding: 12px; margin-bottom: 8px;">
                    <span style="font-weight: 700; color: #10B981;">Step {idx+1}:</span>
                    <span style="color: #F8FAFC; margin-left: 6px;">{item.get('action', 'Clean operation')}</span>
                    <span style="color: #94A3B8; font-size: 0.8rem; margin-left: 12px;">{item.get('timestamp', '')}</span>
                </div>
                """,
                unsafe_allow_html=True
            )
    else:
        st.caption("No data cleaning operations applied to the active session.")
