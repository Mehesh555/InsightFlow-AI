"""
Executive Analytics Dashboard View.
Renders executive summaries, reactive KPI cards (4 in a single row),
custom pinned visualizations, recommended interactive charts with cross-filtering,
and the Custom Visualization Builder modal.
"""
from datetime import datetime
import html
import streamlit as st
import pandas as pd

from components.filters import render_filter_bar
from components.kpi_cards import render_kpi_grid
from components.charts import render_chart_grid, render_custom_visualization_dialog
from components.insight_panels import render_executive_summary_box, render_findings_cards, render_suggested_questions
from agents.kpi_agent import KPIAgent
from agents.chart_agent import ChartAgent
from agents.orchestrator import AgentOrchestrator
from utils.formatting import clean_column_name, format_number


def render_dashboard_view(orchestrator: AgentOrchestrator, is_dark: bool = True):
    """Render main executive analytics dashboard."""
    if "active_df" not in st.session_state or "metadata" not in st.session_state:
        st.info("No dataset is currently loaded. Please upload a dataset or select a sample from the Upload page.")
        if st.button("Go to Dataset Upload", key="dash_goto_upload", width="stretch"):
            st.session_state["active_nav"] = "Overview"
            st.rerun()
        return

    # Check if pipeline has been run; if not, run it automatically
    if "pipeline_results" not in st.session_state:
        df = st.session_state["active_df"]
        meta = st.session_state["metadata"]
        with st.spinner("🤖 Autonomous Multi-Agent Pipeline executing..."):
            results = orchestrator.run_pipeline(
                df=df,
                metadata=meta,
                primary_metric=st.session_state.get("override_primary_metric"),
                target_date=st.session_state.get("override_target_date"),
                is_dark=is_dark
            )
            st.session_state["pipeline_results"] = results

    active_df = st.session_state["active_df"]
    meta = st.session_state["metadata"]
    results = st.session_state["pipeline_results"]

    # -------------------------------------------------------------------------
    # 1. Custom Visualization Builder Modal Trigger
    # -------------------------------------------------------------------------
    if st.session_state.get("open_custom_vis_dialog"):
        st.session_state["open_custom_vis_dialog"] = False
        render_custom_visualization_dialog(active_df, is_dark=is_dark)

    if "edit_custom_idx" in st.session_state and st.session_state["edit_custom_idx"] is not None:
        idx_to_edit = st.session_state.pop("edit_custom_idx")
        render_custom_visualization_dialog(active_df, edit_idx=idx_to_edit, is_dark=is_dark)

    # -------------------------------------------------------------------------
    # 2. Executive Header & Live Status Telemetry
    # -------------------------------------------------------------------------
    header_col1, header_col2 = st.columns([3.5, 1.5])
    with header_col1:
        st.markdown(
            """
            <div style="margin-bottom: 4px;">
                <h1 style="font-size: 2rem; font-weight: 800; color: #F8FAFC; margin: 0; letter-spacing: -0.02em;">
                    Executive Analytics Dashboard
                </h1>
                <p style="color: #94A3B8; font-size: 0.92rem; margin-top: 4px; margin-bottom: 12px;">
                    Dynamic aggregations and multidimensional visual synthesis generated directly from the uploaded dataset.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with header_col2:
        btn_c1, btn_c2 = st.columns(2)
        with btn_c1:
            if st.button("➕ Add Visual", type="primary", width="stretch", key="dash_add_vis_btn", help="Create custom visualization modal"):
                render_custom_visualization_dialog(active_df, is_dark=is_dark)
        with btn_c2:
            if st.button("📥 Export", width="stretch", key="dash_download_report_btn", help="Download analysis reports"):
                st.session_state["active_nav"] = "Reports & Exports"
                st.rerun()

    # Telemetry Badges Strip
    row_count = meta.get("row_count", len(active_df))
    col_count = meta.get("col_count", len(active_df.columns))
    ds_name = meta.get("filename", "Uploaded Dataset")
    analysis_time = datetime.now().strftime("%Y-%m-%d %H:%M")

    st.markdown(
        f"""
        <div style="display: flex; gap: 10px; flex-wrap: wrap; align-items: center; margin-bottom: 16px; padding: 10px 14px; background: #111A2D; border: 1px solid #202B42; border-radius: 10px;">
            <div style="display: flex; align-items: center; gap: 6px;">
                <span style="font-size: 0.85rem;">📁</span>
                <span style="color: #F8FAFC; font-weight: 600; font-size: 0.82rem;">{html.escape(ds_name)}</span>
            </div>
            <div style="color: #202B42;">|</div>
            <div style="color: #94A3B8; font-size: 0.82rem;"><b>{row_count:,}</b> Records</div>
            <div style="color: #202B42;">|</div>
            <div style="color: #94A3B8; font-size: 0.82rem;"><b>{col_count}</b> Attributes</div>
            <div style="color: #202B42;">|</div>
            <div style="display: flex; align-items: center; gap: 6px;">
                <span style="display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #10B981; box-shadow: 0 0 8px #10B981;"></span>
                <span style="color: #34D399; font-weight: 700; font-size: 0.78rem; text-transform: uppercase;">Live Data</span>
            </div>
            <div style="color: #202B42;">|</div>
            <div style="color: #64748B; font-size: 0.78rem;">Analysis: {analysis_time}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # -------------------------------------------------------------------------
    # 3. Dynamic Global Filter Bar & Cross-Filter
    # -------------------------------------------------------------------------
    filtered_df, filter_count, filter_descs = render_filter_bar(active_df, is_dark=is_dark)

    # Handle empty filtered slice gracefully
    if filter_count > 0 and len(filtered_df) == 0:
        st.warning("⚠️ No records match the active filter criteria. Adjust your filters or click 'Reset Filters' above to restore data.")
        return

    chosen_metric = st.session_state.get("override_primary_metric") or results.get("chosen_metric")
    chosen_date = st.session_state.get("override_target_date") or results.get("chosen_date")
    has_filter_active = filter_count > 0 and len(filtered_df) != len(active_df)
    has_metric_override = (chosen_metric != results.get("chosen_metric")) or (chosen_date != results.get("chosen_date"))

    # Recalculate KPIs and charts dynamically from active slice or override
    slice_df = filtered_df if len(filtered_df) > 0 else active_df

    if has_filter_active or has_metric_override:
        # Dynamic KPIs
        kpi_agent = KPIAgent(slice_df, primary_metric=chosen_metric, target_date=chosen_date)
        display_kpis = kpi_agent.run()

        # Dynamic Charts
        chart_agent = ChartAgent(slice_df, results["profile"], results["analysis"], is_dark=is_dark)
        display_charts = chart_agent.run()

        # Dynamic summary for filtered slice
        summary_text = (
            f"Filtered analysis over **{len(slice_df):,} records** ({len(slice_df)/len(active_df)*100:.1f}% of total). "
            f"Active filters: {', '.join(filter_descs)}. "
        )
        if chosen_metric and chosen_metric in slice_df.columns:
            m_mean = slice_df[chosen_metric].mean()
            m_sum = slice_df[chosen_metric].sum()
            summary_text += f"Primary metric **{clean_column_name(chosen_metric)}** evaluates to an average of **{m_mean:,.2f}** (total **{format_number(m_sum)}**)."
    else:
        display_kpis = results["kpis"]
        display_charts = results["charts"]
        summary_text = results["insights"]["executive_summary"]

    # -------------------------------------------------------------------------
    # 4. Dynamic AI Executive Summary Section
    # -------------------------------------------------------------------------
    render_executive_summary_box(summary_text, is_dark=is_dark)

    # -------------------------------------------------------------------------
    # 5. Interactive KPI Cards (4 in a single row on desktop)
    # -------------------------------------------------------------------------
    st.markdown(
        """
        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 10px; margin-bottom: 12px;">
            <h4 style="margin: 0; font-size: 1.15rem; font-weight: 700; color: #F8FAFC;">
                📈 Key Performance Indicators
            </h4>
            <span style="color: #94A3B8; font-size: 0.78rem;">Dynamic aggregations & statistical baseline</span>
        </div>
        """,
        unsafe_allow_html=True
    )
    # Ensure 4 KPI cards in single row on desktop
    render_kpi_grid(display_kpis[:4], is_dark=is_dark)

    st.markdown("")

    # -------------------------------------------------------------------------
    # 6. Pinned Custom Visualizations (If Any)
    # -------------------------------------------------------------------------
    pinned_charts = st.session_state.get("custom_visualizations", [])
    if pinned_charts:
        st.markdown(
            f"""
            <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 15px; margin-bottom: 12px;">
                <div style="display: flex; align-items: center; gap: 8px;">
                    <h4 style="margin: 0; font-size: 1.15rem; font-weight: 700; color: #F8FAFC;">
                        📌 Pinned Custom Visualizations
                    </h4>
                    <span style="background: rgba(99, 102, 241, 0.2); color: #818CF8; border: 1px solid rgba(99, 102, 241, 0.4); font-size: 0.72rem; font-weight: 700; padding: 1px 8px; border-radius: 9999px;">
                        {len(pinned_charts)} Active
                    </span>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
        render_chart_grid(
            pinned_charts,
            is_dark=is_dark,
            allow_custom_actions=True,
            key_prefix="pinned",
            df_for_custom=slice_df
        )
        st.divider()

    # -------------------------------------------------------------------------
    # 7. Autonomous Executive Visualizations Suite
    # -------------------------------------------------------------------------
    st.markdown(
        """
        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 10px; margin-bottom: 12px;">
            <h4 style="margin: 0; font-size: 1.15rem; font-weight: 700; color: #F8FAFC;">
                📊 Autonomous Visualizations Suite
            </h4>
            <span style="color: #94A3B8; font-size: 0.78rem;">Click on data points to cross-filter the entire dashboard</span>
        </div>
        """,
        unsafe_allow_html=True
    )
    render_chart_grid(
        display_charts,
        is_dark=is_dark,
        allow_custom_actions=False,
        key_prefix="auto",
        df_for_custom=slice_df
    )

    st.divider()

    # -------------------------------------------------------------------------
    # 8. Key Analytical Discoveries & Next Inquiries
    # -------------------------------------------------------------------------
    col_f, col_q = st.columns([3, 2])
    with col_f:
        st.markdown(
            """
            <h4 style="margin-top: 0; font-size: 1.1rem; font-weight: 700; color: #F8FAFC; margin-bottom: 12px;">
                🔍 Grounded Key Analytical Discoveries
            </h4>
            """,
            unsafe_allow_html=True
        )
        render_findings_cards(results["insights"]["key_findings"][:3], is_dark=is_dark)

    with col_q:
        render_suggested_questions(results["insights"]["suggested_questions"])
