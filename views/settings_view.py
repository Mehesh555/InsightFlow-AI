"""
Platform Settings and Configuration View.
Manages theme preferences, visualization sampling limits,
statistical thresholds, and optional LLM keys.
"""
import streamlit as st
from config.settings import settings


def render_settings_view(is_dark: bool = True):
    """Render Platform Settings view."""
    card_bg = "#111A2D" if is_dark else "#FFFFFF"
    border_color = "#202B42" if is_dark else "rgba(148, 163, 184, 0.3)"

    st.markdown("### ⚙️ Platform Settings & Configuration")
    st.markdown(
        "<p style='color: #94A3B8; font-size: 0.95rem; margin-top: -8px; margin-bottom: 20px;'>"
        "Configure dashboard behavior, visualization sampling parameters, and optional AI integrations."
        "</p>",
        unsafe_allow_html=True
    )

    # 1. Visualization & Performance Settings
    st.markdown("#### 📊 Visualization & Performance Controls")
    c1, c2 = st.columns(2)
    with c1:
        st.number_input(
            "Scatter Plot Max Sampling Size",
            min_value=500,
            max_value=10000,
            value=settings.VISUALIZATION_SAMPLE_SIZE,
            step=500,
            help="Limits row count on expensive scatter/box plots to maintain sub-second interactivity."
        )
    with c2:
        st.number_input(
            "Maximum Executive Recommended Charts",
            min_value=2,
            max_value=10,
            value=settings.MAX_EXECUTIVE_CHARTS,
            step=1,
            help="Maximum charts recommended on the Executive Dashboard."
        )

    st.divider()

    # 2. Data Quality & Statistical Thresholds
    st.markdown("#### 🛡️ Statistical Quality Thresholds")
    q1, q2 = st.columns(2)
    with q1:
        st.slider("Outlier IQR Multiplier", min_value=1.0, max_value=3.0, value=settings.OUTLIER_IQR_MULTIPLIER, step=0.1)
    with q2:
        st.slider("Outlier Z-Score Threshold", min_value=2.0, max_value=5.0, value=settings.OUTLIER_ZSCORE_THRESHOLD, step=0.5)

    st.divider()

    # 3. Optional AI Integration Status
    st.markdown("#### 🤖 Optional LLM Integration")
    has_llm = settings.has_llm_configured
    status_color = "#10B981" if has_llm else "#64748B"
    status_label = "Configured & Active" if has_llm else "Not Configured (Operating on Deterministic Statistical Fallback)"

    st.markdown(
        f"""
        <div style="background: {card_bg}; border: 1px solid {border_color}; border-radius: 10px; padding: 16px; margin-bottom: 12px;">
            <div style="font-weight: 700; color: #F8FAFC; margin-bottom: 4px;">LLM Engine Status</div>
            <div style="color: {status_color}; font-weight: 600; font-size: 0.88rem;">● {status_label}</div>
            <div style="color: #94A3B8; font-size: 0.8rem; margin-top: 6px;">
                InsightFlow AI operates completely offline with deterministic statistical analytics,
                providing 100% mathematical accuracy without requiring external AI APIs.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
