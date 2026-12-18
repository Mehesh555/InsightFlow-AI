"""
Home / Welcome View.
Landing page showcasing platform capabilities, quick-start sample datasets,
and seamless ingestion shortcuts.
"""
from pathlib import Path
import streamlit as st
import pandas as pd

from config.settings import settings
from views.upload_view import SAMPLE_DATASETS, SAMPLE_DATA_DIR
from core.file_loader import FileLoader
from agents.orchestrator import AgentOrchestrator


def render_home_view(orchestrator: AgentOrchestrator, is_dark: bool = True):
    """Render modern Home / Welcome page with enterprise SaaS styling."""
    card_bg = "#111A2D" if is_dark else "#FFFFFF"
    border_color = "#202B42" if is_dark else "rgba(148, 163, 184, 0.3)"
    text_color = "#F8FAFC" if is_dark else "#0F172A"
    muted_color = "#94A3B8" if is_dark else "#64748B"

    # Hero Banner
    st.markdown(
        f"""
        <div style="background: linear-gradient(135deg, rgba(99, 102, 241, 0.15) 0%, rgba(6, 182, 212, 0.08) 50%, rgba(17, 26, 45, 0.95) 100%);
                    border: 1px solid {border_color}; border-radius: 16px; padding: 36px 32px; margin-bottom: 24px; box-shadow: 0 8px 24px rgba(0,0,0,0.2);">
            <div style="display: inline-block; background: rgba(99, 102, 241, 0.2); border: 1px solid rgba(99, 102, 241, 0.4); border-radius: 9999px; padding: 4px 14px; margin-bottom: 12px;">
                <span style="color: #818CF8; font-size: 0.78rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em;">
                    ⚡ Autonomous Data Analyst Platform
                </span>
            </div>
            <h1 style="font-size: 2.6rem; font-weight: 800; color: #F8FAFC; margin: 0 0 10px 0; letter-spacing: -0.03em;">
                InsightFlow AI
            </h1>
            <p style="font-size: 1.05rem; color: #94A3B8; max-width: 820px; line-height: 1.6; margin: 0 0 20px 0;">
                Transform any raw dataset into an interactive executive analytics dashboard in seconds.
                Autonomous schema profiling, dynamic KPI cards, multi-dimensional visual synthesis, and grounded statistical intelligence without manual query writing.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Core Capabilities Highlights
    c1, c2, c3, c4 = st.columns(4)
    features = [
        ("📊 Executive Analytics", "Auto-generated 4-card KPI strip, multi-chart layout, and cross-filtering."),
        ("🛠️ Custom Visual Studio", "Interactive modal to craft, preview, and pin 10+ chart formats on the fly."),
        ("🛡️ Autonomous Quality", "Outlier detection, duplicate checks, smart type casting, and clean audit logs."),
        ("🧠 Grounded AI Insights", "Statistically verified summaries, trend discoveries, and actionable takeaways.")
    ]

    for idx, (f_title, f_desc) in enumerate(features):
        with [c1, c2, c3, c4][idx]:
            st.markdown(
                f"""
                <div style="background: {card_bg}; border: 1px solid {border_color}; border-radius: 12px; padding: 18px; min-height: 135px; box-shadow: 0 4px 12px rgba(0,0,0,0.1);">
                    <div style="font-weight: 700; font-size: 0.95rem; color: {text_color}; margin-bottom: 6px;">{f_title}</div>
                    <div style="font-size: 0.8rem; color: {muted_color}; line-height: 1.45;">{f_desc}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)

    # Quick Start: Sample Datasets or Upload
    st.markdown("### 🚀 Quick Start — Select Benchmark Dataset or Ingest New Data")
    st.markdown(
        "<p style='color: #94A3B8; font-size: 0.9rem; margin-top: -8px; margin-bottom: 16px;'>"
        "Click any benchmark dataset below to instantly load and trigger the autonomous multi-agent pipeline."
        "</p>",
        unsafe_allow_html=True
    )

    sample_cols = st.columns(3)
    sample_items = list(SAMPLE_DATASETS.items())

    for idx, (name, info) in enumerate(sample_items[:6]):
        with sample_cols[idx % 3]:
            st.markdown(
                f"""
                <div style="background: {card_bg}; border: 1px solid {border_color}; border-radius: 10px; padding: 14px; margin-bottom: 8px;">
                    <div style="font-weight: 700; font-size: 0.92rem; color: #F8FAFC; margin-bottom: 4px;">{name}</div>
                    <div style="font-size: 0.78rem; color: #94A3B8; margin-bottom: 8px; min-height: 38px;">{info['desc']}</div>
                </div>
                """,
                unsafe_allow_html=True
            )
            if st.button(f"Load {name}", key=f"home_load_{idx}", width="stretch", type="primary" if "Car Sales" in name else "secondary"):
                file_path = SAMPLE_DATA_DIR / info["file"]
                if file_path.exists():
                    loader = FileLoader()
                    with st.spinner(f"Ingesting '{name}'..."):
                        df, meta = loader.load_file(file_path, filename=info["file"])
                        st.session_state["raw_df"] = df.copy()
                        st.session_state["active_df"] = df
                        st.session_state["metadata"] = meta
                        # Clear old pipeline results
                        if "pipeline_results" in st.session_state:
                            del st.session_state["pipeline_results"]
                        if "cross_filter" in st.session_state:
                            del st.session_state["cross_filter"]
                        st.session_state["active_nav"] = "Executive Analytics"
                        st.rerun()

    st.divider()

    # Upload shortcut
    col_u1, col_u2 = st.columns([3, 1])
    with col_u1:
        st.markdown(
            f"""
            <div style="color: #94A3B8; font-size: 0.92rem;">
                Have your own business dataset? Upload any <b>CSV, XLSX, or XLS</b> file with up to 100MB of data.
            </div>
            """,
            unsafe_allow_html=True
        )
    with col_u2:
        if st.button("📤 Ingest Custom File", width="stretch", type="primary"):
            st.session_state["active_nav"] = "Overview"
            st.rerun()
