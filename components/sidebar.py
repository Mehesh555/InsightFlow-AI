"""
Sidebar navigation, dataset telemetry, and agent status monitor.
Modern enterprise dark SaaS aesthetic matching #0B1020 sidebar background.
"""
from typing import Dict, Any, List, Optional
import streamlit as st
from utils.formatting import clean_column_name, format_bytes


def render_sidebar(
    metadata: Optional[Dict[str, Any]] = None,
    quality_score: Optional[float] = None,
    pipeline_logs: Optional[List[Dict[str, Any]]] = None,
    candidate_metrics: Optional[List[str]] = None,
    candidate_dates: Optional[List[str]] = None,
    active_filters_count: int = 0
) -> str:
    """
    Render main collapsible sidebar and return active navigation page name.
    """
    with st.sidebar:
        # App Branding Header
        st.markdown(
            """
            <div style="display: flex; align-items: center; margin-bottom: 18px;">
                <div style="background: linear-gradient(135deg, #6366F1 0%, #3B82F6 100%); width: 38px; height: 38px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px; margin-right: 12px; box-shadow: 0 4px 12px rgba(99, 102, 241, 0.35);">
                    ⚡
                </div>
                <div>
                    <h2 style="margin: 0; font-size: 1.25rem; font-weight: 800; color: #F8FAFC; letter-spacing: -0.02em;">InsightFlow AI</h2>
                    <span style="font-size: 0.72rem; color: #818CF8; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em;">Enterprise Analytics</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.divider()

        # Navigation Options (Enterprise SaaS Modules)
        pages = [
            "🏠 Home / Welcome",
            "📋 Overview",
            "📊 Executive Analytics",
            "🤖 AI Data Chat",
            "🛠️ Custom Dashboard Studio",
            "🛡️ Data Quality",
            "🔎 Explore Data",
            "💡 AI Insights",
            "📑 Reports & Exports",
            "📜 Analysis History",
            "⚙️ Settings"
        ]

        # Determine default page: if data loaded, prefer Executive Analytics or current nav; else Home / Welcome
        current_nav = st.session_state.get("active_nav")
        if not current_nav:
            current_nav = "📊 Executive Analytics" if metadata else "🏠 Home / Welcome"

        nav_idx = 0
        for i, p in enumerate(pages):
            if current_nav in p or p in current_nav:
                nav_idx = i
                break

        selected_page = st.radio(
            "Navigation Menu",
            options=pages,
            index=nav_idx,
            key="sidebar_nav_radio",
            label_visibility="collapsed"
        )
        st.session_state["active_nav"] = selected_page

        st.divider()

        # Active Dataset Status Card (if dataset loaded)
        if metadata:
            st.markdown(
                """
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                    <span style="font-size: 0.75rem; font-weight: 700; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em;">Active Dataset</span>
                    <span style="display: inline-block; width: 6px; height: 6px; border-radius: 50%; background: #10B981; box-shadow: 0 0 6px #10B981;"></span>
                </div>
                """,
                unsafe_allow_html=True
            )
            q_color = "#10B981" if (quality_score or 100) >= 80 else ("#F59E0B" if (quality_score or 100) >= 60 else "#EF4444")

            st.markdown(
                f"""
                <div style="background: #111A2D; border: 1px solid #202B42; border-radius: 10px; padding: 12px; margin-bottom: 12px;">
                    <div style="font-weight: 700; font-size: 0.88rem; color: #F8FAFC; margin-bottom: 4px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                        {metadata.get('filename', 'Dataset')}
                    </div>
                    <div style="font-size: 0.74rem; color: #94A3B8;">
                        <b>{metadata.get('row_count', 0):,}</b> rows × <b>{metadata.get('col_count', 0)}</b> cols
                    </div>
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 8px; border-top: 1px solid rgba(148, 163, 184, 0.1); padding-top: 6px;">
                        <span style="font-size: 0.72rem; color: #94A3B8;">Health Score:</span>
                        <span style="background: rgba(16, 185, 129, 0.15); color: {q_color}; font-weight: 700; font-size: 0.75rem; padding: 1px 7px; border-radius: 9999px;">
                            {quality_score or 100.0} / 100
                        </span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

            # Column Metric Overrides
            if candidate_metrics and len(candidate_metrics) > 1:
                cur_metric = st.session_state.get("override_primary_metric", candidate_metrics[0])
                metric_idx = candidate_metrics.index(cur_metric) if cur_metric in candidate_metrics else 0
                chosen_metric = st.selectbox(
                    "Primary KPI Metric",
                    options=candidate_metrics,
                    index=metric_idx,
                    key="sb_select_metric"
                )
                if chosen_metric != cur_metric:
                    st.session_state["override_primary_metric"] = chosen_metric
                    st.rerun()

            if candidate_dates and len(candidate_dates) > 1:
                cur_date = st.session_state.get("override_target_date", candidate_dates[0])
                date_idx = candidate_dates.index(cur_date) if cur_date in candidate_dates else 0
                chosen_date = st.selectbox(
                    "Target Date Column",
                    options=candidate_dates,
                    index=date_idx,
                    key="sb_select_date"
                )
                if chosen_date != cur_date:
                    st.session_state["override_target_date"] = chosen_date
                    st.rerun()

            # Active Filters Alert
            if active_filters_count > 0:
                st.info(f"⚡ {active_filters_count} active filter(s) slicing views.")

            # Agent Pipeline Status Monitor
            with st.expander("🤖 Agent Workflow Monitor", expanded=False):
                if pipeline_logs:
                    for log in pipeline_logs:
                        st.markdown(
                            f"<div style='font-size: 0.74rem; color: #94A3B8; margin-bottom: 4px; display: flex; justify-content: space-between;'>"
                            f"<span>✅ {log['stage']}</span>"
                            f"<span style='color: #818CF8;'>{log['duration']}</span>"
                            f"</div>",
                            unsafe_allow_html=True
                        )
                else:
                    st.caption("All analytical agents idle / waiting.")

            # Quick button to upload/switch dataset
            if st.button("🔄 Ingest / Switch Dataset", width="stretch", key="sb_switch_dataset_btn"):
                st.session_state["active_nav"] = "📋 Overview"
                st.rerun()

        # Theme Selector & Footer
        st.divider()
        is_dark = st.toggle("🌙 Dark SaaS Theme", value=st.session_state.get("is_dark_theme", True), key="theme_toggle")
        st.session_state["is_dark_theme"] = is_dark

        return selected_page
