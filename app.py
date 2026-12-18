"""
InsightFlow AI — Autonomous Data Analyst Agent.
Main Streamlit application entrypoint.
Upgraded with modern Enterprise Dark SaaS UI and responsive routing.
"""
import sys
from pathlib import Path

# Add project root to path for clean imports
project_root = Path(__file__).resolve().parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st

from config.settings import settings
from agents.orchestrator import AgentOrchestrator
from components.sidebar import render_sidebar
from views.home_view import render_home_view
from views.upload_view import render_upload_view
from views.dashboard_view import render_dashboard_view
from views.data_quality_view import render_data_quality_view
from views.explore_view import render_explore_view
from views.insights_view import render_insights_view
from views.reports_view import render_reports_view
from views.history_view import render_history_view
from views.settings_view import render_settings_view
from views.ask_data_view import render_ask_data_view
from components.charts import render_custom_chart_builder


def inject_custom_styles(is_dark: bool):
    """Inject modern SaaS CSS with Dark Navy palette (#080D1B, #111A2D, #202B42)."""
    bg_main = "#080D1B" if is_dark else "#F8FAFC"
    bg_sidebar = "#0B1020" if is_dark else "#FFFFFF"
    bg_card = "#111A2D" if is_dark else "#FFFFFF"
    text_main = "#F8FAFC" if is_dark else "#0F172A"
    text_muted = "#94A3B8" if is_dark else "#64748B"
    border_color = "#202B42" if is_dark else "rgba(148, 163, 184, 0.25)"
    primary_color = "#6366F1" if is_dark else "#4F46E5"

    st.markdown(
        f"""
        <style>
            /* Root & Global Typography */
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
            
            html, body, .stApp, h1, h2, h3, h4, h5, h6, p, label, textarea, input, select {{
                font-family: 'Inter', system-ui, -apple-system, sans-serif;
            }}

            /* Explicitly protect Streamlit's Material Symbols and Icon fonts from font overrides */
            .material-symbols-rounded,
            .material-symbols-outlined,
            .material-icons,
            [data-testid*="stIcon"],
            [data-testid="stIconMaterial"],
            [class*="material-symbols"],
            span[data-testid="stExpanderToggleIcon"] {{
                font-family: "Material Symbols Rounded", "Material Symbols Outlined", "Material Icons", sans-serif !important;
                display: inline-block !important;
                font-style: normal !important;
                font-weight: normal !important;
                font-variant: normal !important;
                text-transform: none !important;
                -webkit-font-smoothing: antialiased !important;
            }}

            /* App Canvas & Main Container with strict overflow protection */
            .stApp {{
                background-color: {bg_main} !important;
                overflow-x: hidden !important;
            }}
            .main {{
                overflow-x: hidden !important;
            }}
            section[data-testid="stSidebar"] {{
                background-color: {bg_sidebar} !important;
                border-right: 1px solid {border_color} !important;
            }}
            .main .block-container {{
                padding-top: 1.5rem !important;
                padding-bottom: 3.5rem !important;
                padding-left: 1.5rem !important;
                padding-right: 1.5rem !important;
                max-width: 100% !important;
                box-sizing: border-box !important;
            }}

            /* Sleek Custom Scrollbars */
            ::-webkit-scrollbar {{
                width: 6px;
                height: 6px;
            }}
            ::-webkit-scrollbar-track {{
                background: {bg_main};
            }}
            ::-webkit-scrollbar-thumb {{
                background: #202B42;
                border-radius: 4px;
            }}
            ::-webkit-scrollbar-thumb:hover {{
                background: #334155;
            }}

            /* Streamlit Metric Card Enhancements */
            [data-testid="stMetric"] {{
                background: {bg_card} !important;
                border: 1px solid {border_color} !important;
                border-radius: 12px !important;
                padding: 14px 18px !important;
                box-shadow: 0 4px 14px rgba(0, 0, 0, 0.15) !important;
            }}
            [data-testid="stMetricLabel"] {{
                font-size: 0.78rem !important;
                font-weight: 700 !important;
                color: {text_muted} !important;
                text-transform: uppercase;
                letter-spacing: 0.05em;
            }}
            [data-testid="stMetricValue"] {{
                font-size: 1.65rem !important;
                font-weight: 800 !important;
                color: {text_main} !important;
            }}

            /* Buttons & Interactivity */
            .stButton > button {{
                border-radius: 8px !important;
                font-weight: 600 !important;
                font-size: 0.88rem !important;
                border: 1px solid {border_color} !important;
                transition: all 0.2s ease !important;
                white-space: nowrap !important;
                overflow: hidden !important;
                text-overflow: ellipsis !important;
            }}
            .stButton > button[kind="primary"] {{
                background: linear-gradient(135deg, #6366F1 0%, #4F46E5 100%) !important;
                border: 1px solid #818CF8 !important;
                box-shadow: 0 4px 14px rgba(99, 102, 241, 0.3) !important;
            }}
            .stButton > button:hover {{
                transform: translateY(-1px) !important;
                box-shadow: 0 4px 16px rgba(99, 102, 241, 0.35) !important;
            }}

            /* Dataframe styling */
            [data-testid="stDataFrame"] {{
                background: {bg_card} !important;
                border: 1px solid {border_color} !important;
                border-radius: 10px !important;
                overflow: hidden !important;
                max-width: 100% !important;
            }}

            /* Expander Styling */
            .streamlit-expanderHeader, [data-testid="stExpander"] > details > summary {{
                background-color: {bg_card} !important;
                border: 1px solid {border_color} !important;
                border-radius: 8px !important;
                font-weight: 600 !important;
                font-size: 0.92rem !important;
                color: {text_main} !important;
            }}

            /* Sidebar Radio Navigation Active Styling */
            section[data-testid="stSidebar"] div[data-testid="stRadio"] > div[role="radiogroup"] > label {{
                background: transparent;
                border: 1px solid transparent;
                padding: 8px 12px;
                border-radius: 8px;
                margin-bottom: 3px;
                width: 100%;
                color: #94A3B8 !important;
                font-weight: 500 !important;
                transition: all 0.2s ease;
            }}
            section[data-testid="stSidebar"] div[data-testid="stRadio"] > div[role="radiogroup"] > label:hover {{
                background: #111A2D;
                border-color: #202B42;
                color: #F8FAFC !important;
            }}
            section[data-testid="stSidebar"] div[data-testid="stRadio"] > div[role="radiogroup"] > label:has(input:checked) {{
                background: rgba(99, 102, 241, 0.18) !important;
                border-color: rgba(99, 102, 241, 0.4) !important;
                border-left: 3px solid #6366F1 !important;
                color: #818CF8 !important;
                font-weight: 700 !important;
            }}

            /* Modal Dialog Styling */
            div[data-testid="stDialog"] {{
                background-color: #0B1020 !important;
                border: 1px solid {border_color} !important;
                border-radius: 16px !important;
                box-shadow: 0 12px 36px rgba(0,0,0,0.5) !important;
            }}
            div[data-testid="stDialog"] [data-testid="stDialogHeader"] {{
                border-bottom: 1px solid {border_color} !important;
                padding-bottom: 12px !important;
            }}

            /* Horizontal Radio Buttons as Interactive Pills in Modal */
            div[data-testid="stDialog"] div[data-testid="stRadio"] > div[role="radiogroup"] {{
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
            }}
            div[data-testid="stDialog"] div[data-testid="stRadio"] > div[role="radiogroup"] > label {{
                background: #111A2D !important;
                border: 1px solid #202B42 !important;
                padding: 6px 14px !important;
                border-radius: 8px !important;
                cursor: pointer !important;
                transition: all 0.2s ease !important;
                color: #94A3B8 !important;
            }}
            div[data-testid="stDialog"] div[data-testid="stRadio"] > div[role="radiogroup"] > label:hover {{
                border-color: #6366F1 !important;
                color: #F8FAFC !important;
                background: #1E293B !important;
            }}
            div[data-testid="stDialog"] div[data-testid="stRadio"] > div[role="radiogroup"] > label:has(input:checked) {{
                background: rgba(99, 102, 241, 0.25) !important;
                border-color: #6366F1 !important;
                color: #818CF8 !important;
                font-weight: 700 !important;
            }}

            /* Plotly Chart Card Containers */
            div[data-testid="stPlotlyChart"] {{
                background: {bg_card};
                border: 1px solid {border_color};
                border-radius: 12px;
                padding: 8px;
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12);
                transition: transform 0.2s ease, box-shadow 0.2s ease;
            }}
            div[data-testid="stPlotlyChart"]:hover {{
                border-color: rgba(99, 102, 241, 0.4);
                box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2);
            }}

            /* Input Fields Styling */
            div[data-baseweb="select"] > div {{
                background-color: {bg_card} !important;
                border-color: {border_color} !important;
                border-radius: 8px !important;
                color: {text_main} !important;
            }}
            div[data-baseweb="input"] > div {{
                background-color: {bg_card} !important;
                border-color: {border_color} !important;
                border-radius: 8px !important;
                color: {text_main} !important;
            }}
        </style>
        """,
        unsafe_allow_html=True
    )


def main():
    # Page Configuration
    st.set_page_config(
        page_title="InsightFlow AI — Autonomous Data Analyst",
        page_icon="⚡",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Initialize Session State
    if "is_dark_theme" not in st.session_state:
        st.session_state["is_dark_theme"] = True

    is_dark = st.session_state["is_dark_theme"]
    inject_custom_styles(is_dark)

    # Orchestrator Singleton
    if "orchestrator" not in st.session_state:
        st.session_state["orchestrator"] = AgentOrchestrator()
    orchestrator: AgentOrchestrator = st.session_state["orchestrator"]

    # Gather Telemetry for Sidebar
    metadata = st.session_state.get("metadata")
    quality_score = None
    pipeline_logs = None
    candidate_metrics = None
    candidate_dates = None

    if "pipeline_results" in st.session_state:
        results = st.session_state["pipeline_results"]
        quality_score = results["quality"].get("quality_score")
        pipeline_logs = results.get("pipeline_logs")
        candidate_metrics = results["profile"].get("candidate_metrics")
        candidate_dates = results["profile"].get("candidate_dates")
    elif metadata:
        candidate_metrics = metadata.get("column_types", {}).get("numeric")
        candidate_dates = metadata.get("column_types", {}).get("datetime")

    # Render Sidebar & Get Active Page
    active_page = render_sidebar(
        metadata=metadata,
        quality_score=quality_score,
        pipeline_logs=pipeline_logs,
        candidate_metrics=candidate_metrics,
        candidate_dates=candidate_dates,
        active_filters_count=0
    )

    # Clean router matching all 10 modules
    if "Home" in active_page:
        render_home_view(orchestrator, is_dark=is_dark)
    elif "Overview" in active_page or "Upload" in active_page:
        render_upload_view(orchestrator, is_dark=is_dark)
    elif "Executive Analytics" in active_page or "Executive Dashboard" in active_page:
        render_dashboard_view(orchestrator, is_dark=is_dark)
    elif "AI Data Chat" in active_page or "Ask" in active_page:
        render_ask_data_view(orchestrator, is_dark=is_dark)
    elif "Data Quality" in active_page:
        render_data_quality_view(orchestrator, is_dark=is_dark)
    elif "Explore Data" in active_page:
        render_explore_view(is_dark=is_dark)
    elif "AI Insights" in active_page:
        render_insights_view(orchestrator, is_dark=is_dark)
    elif "Custom Dashboard Studio" in active_page:
        if "active_df" in st.session_state:
            render_custom_chart_builder(st.session_state["active_df"], is_dark=is_dark)
        else:
            st.info("Please load or ingest a dataset first to access the Custom Dashboard Studio.")
            if st.button("Go to Dataset Overview"):
                st.session_state["active_nav"] = "📋 Overview"
                st.rerun()
    elif "Reports & Exports" in active_page:
        render_reports_view(orchestrator, is_dark=is_dark)
    elif "Analysis History" in active_page:
        render_history_view(is_dark=is_dark)
    elif "Settings" in active_page:
        render_settings_view(is_dark=is_dark)
    else:
        render_home_view(orchestrator, is_dark=is_dark)


if __name__ == "__main__":
    main()
