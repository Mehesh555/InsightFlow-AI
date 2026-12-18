"""
AI Insights and Statistical Deep Dive View.
Presents executive narrative summaries, grounded findings, time-series dynamics,
anomaly investigations, and data limitations.
"""
import streamlit as st
import pandas as pd

from components.insight_panels import render_executive_summary_box, render_findings_cards, render_suggested_questions
from core.chart_builder import ChartBuilder
from agents.orchestrator import AgentOrchestrator
from utils.formatting import clean_column_name


def render_insights_view(orchestrator: AgentOrchestrator, is_dark: bool = True):
    """Render comprehensive AI insights and statistical deep dive."""
    if "pipeline_results" not in st.session_state:
        st.info("No active analysis results available. Please run the analysis from the Dashboard or Upload page.")
        return

    results = st.session_state["pipeline_results"]
    insights = results["insights"]
    analysis = results["analysis"]
    profile = results["profile"]

    st.markdown("### 💡 Autonomous AI Insights & Deep Dive")
    st.write(
        "Synthesized findings backed by deterministic statistical calculations. "
        "Every observation includes explicit computational evidence and caveats."
    )

    # 1. Executive Narrative
    render_executive_summary_box(insights["executive_summary"], is_dark=is_dark)

    tab_findings, tab_corrs, tab_anom, tab_trends, tab_limitations = st.tabs([
        "🔍 Key Discoveries",
        "🔗 Correlation Matrix",
        "⚠️ Anomaly Deep Dive",
        "📈 Trend & Dynamics",
        "⚖️ Data Caveats & Limitations"
    ])

    # ---------------- TAB 1: KEY FINDINGS ----------------
    with tab_findings:
        st.markdown("#### Primary Evidence-Backed Findings")
        render_findings_cards(insights["key_findings"], is_dark=is_dark)

        st.markdown("")
        render_suggested_questions(insights["suggested_questions"])

    # ---------------- TAB 2: CORRELATION MATRIX ----------------
    with tab_corrs:
        st.markdown("#### Inter-Metric Dependencies")
        corr_matrix = analysis.get("correlation_matrix")
        corr_pairs = analysis.get("correlation_pairs", [])

        if corr_matrix is not None and not corr_matrix.empty:
            fig = ChartBuilder.create_correlation_heatmap(corr_matrix, is_dark=is_dark)
            st.plotly_chart(fig, width="stretch", key="insights_heatmap")

            if corr_pairs:
                st.markdown("##### Statistically Significant Correlation Pairs")
                pair_rows = [{
                    "Feature A": clean_column_name(p["col1"]),
                    "Feature B": clean_column_name(p["col2"]),
                    "Pearson r": f"{p['correlation']:.3f}",
                    "Relationship": p["relationship"],
                    "p-value": f"{p['p_value']:.4f}" if p['p_value'] is not None else "N/A",
                    "Statistically Significant": "✅ Yes (p < 0.05)" if p["is_significant"] else "❌ No"
                } for p in corr_pairs]
                st.dataframe(pd.DataFrame(pair_rows), width="stretch")
        else:
            st.info("Not enough numeric columns available to evaluate feature correlations.")

    # ---------------- TAB 3: ANOMALY DEEP DIVE ----------------
    with tab_anom:
        st.markdown("#### Statistical Outliers & Anomalies (|z| > 3.0)")
        anomalies = analysis.get("anomalies", [])

        if not anomalies:
            st.success("No severe statistical anomalies (>3 std deviations) detected across candidate metrics.")
        else:
            for anom in anomalies:
                st.markdown(f"##### Outliers in '{clean_column_name(anom['metric'])}'")
                st.caption(f"Detected **{anom['count']:,} records** ({anom['percentage']}% of dataset). Showing top extreme samples:")
                st.dataframe(anom["sample"], width="stretch")

    # ---------------- TAB 4: TREND & DYNAMICS ----------------
    with tab_trends:
        st.markdown("#### Temporal Evolution & Trajectory")
        ts_summary = analysis.get("time_series_summary", {})
        ts_data = analysis.get("time_series_data")

        if ts_data is not None and not ts_data.empty:
            date_col = profile["candidate_dates"][0]
            metric_col = profile["candidate_metrics"][0]
            fig = ChartBuilder.create_line_chart(
                ts_data, date_col=date_col, metric_col=metric_col, is_dark=is_dark
            )
            st.plotly_chart(fig, width="stretch", key="insights_trend_line")

            if ts_summary:
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Trajectory", ts_summary.get("direction", "Flat"))
                m2.metric("Net Change", f"{ts_summary.get('overall_growth_pct', 0.0):+.1f}%")
                m3.metric("Linear Fit (R²)", f"{ts_summary.get('r_squared', 0.0):.3f}")
                m4.metric("Regression Slope", f"{ts_summary.get('slope', 0.0):.3f}")
        else:
            st.info("No chronological date column detected. Longitudinal trend analysis is unavailable.")

    # ---------------- TAB 5: DATA LIMITATIONS ----------------
    with tab_limitations:
        st.markdown("#### Methodological Limitations & Analytical Caveats")
        limitations = insights.get("data_limitations", [])
        for lim in limitations:
            st.markdown(
                f"""
                <div style="background: {'rgba(239, 68, 68, 0.08)' if is_dark else '#FEF2F2'}; border-left: 4px solid #EF4444; padding: 12px 16px; border-radius: 6px; margin-bottom: 8px;">
                    <span style="color: {'#FCA5A5' if is_dark else '#991B1B'}; font-size: 0.9rem;">⚠️ {lim}</span>
                </div>
                """,
                unsafe_allow_html=True
            )
