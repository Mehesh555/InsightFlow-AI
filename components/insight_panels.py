"""
Insight visual components.
Renders executive callout summaries, grounded finding cards, and clickable inquiry chips.
"""
from typing import Dict, List, Any
import streamlit as st


def render_executive_summary_box(summary_text: str, is_dark: bool = True):
    """Render executive narrative callout in modern dark SaaS card."""
    bg = "linear-gradient(135deg, rgba(99, 102, 241, 0.12) 0%, rgba(17, 26, 45, 0.95) 100%)" if is_dark else "linear-gradient(135deg, #EEF2FF 0%, #FFFFFF 100%)"
    border = "#6366F1" if is_dark else "#4F46E5"
    box_border = "#202B42" if is_dark else "rgba(99, 102, 241, 0.2)"
    text_color = "#F8FAFC" if is_dark else "#1E293B"

    html = f"""
    <div style="background: {bg}; border: 1px solid {box_border}; border-left: 4px solid {border}; border-radius: 12px; padding: 18px 22px; margin-bottom: 20px; box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);">
        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 1.15rem;">🧠</span>
                <span style="color: #818CF8; font-weight: 700; font-size: 0.95rem; text-transform: uppercase; letter-spacing: 0.05em;">Dynamic AI Executive Summary</span>
            </div>
            <span style="background: rgba(99, 102, 241, 0.15); color: #A5B4FC; border: 1px solid rgba(99, 102, 241, 0.3); font-size: 0.68rem; font-weight: 700; padding: 2px 8px; border-radius: 9999px;">
                LIVE SYNTHESIS
            </span>
        </div>
        <div style="color: {text_color}; font-size: 0.96rem; line-height: 1.65;">
            {summary_text}
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_findings_cards(findings: List[Dict[str, Any]], is_dark: bool = True):
    """Render structured key findings cards with supporting statistical evidence."""
    if not findings:
        st.info("No significant findings detected.")
        return

    for idx, f in enumerate(findings):
        title = f.get("title", "Observation")
        desc = f.get("description", "")
        evidence = f.get("evidence", "")
        severity = f.get("severity", "neutral")
        category = f.get("category", "General")

        color_map = {
            "positive": ("#10B981", "rgba(16, 185, 129, 0.15)"),
            "highlight": ("#6366F1", "rgba(99, 102, 241, 0.15)"),
            "neutral": ("#8B5CF6", "rgba(139, 92, 246, 0.15)"),
            "alert": ("#EF4444", "rgba(239, 68, 68, 0.15)"),
            "info": ("#06B6D4", "rgba(6, 182, 212, 0.15)")
        }
        accent, badge_bg = color_map.get(severity, ("#64748B", "rgba(100, 116, 139, 0.15)"))
        card_bg = "#111A2D" if is_dark else "#FFFFFF"
        border = "#202B42" if is_dark else "rgba(148, 163, 184, 0.2)"

        card_html = f"""
        <div style="background: {card_bg}; border: 1px solid {border}; border-radius: 12px; padding: 16px; margin-bottom: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                <span style="font-weight: 700; font-size: 0.95rem; color: {'#F8FAFC' if is_dark else '#0F172A'};">{title}</span>
                <span style="background: {badge_bg}; color: {accent}; font-size: 0.72rem; font-weight: 600; padding: 2px 8px; border-radius: 9999px;">{category}</span>
            </div>
            <div style="color: {'#CBD5E1' if is_dark else '#475569'}; font-size: 0.88rem; line-height: 1.5; margin-bottom: 8px;">
                {desc}
            </div>
            <div style="font-family: monospace; font-size: 0.78rem; color: {'#94A3B8' if is_dark else '#64748B'}; background: {'#080D1B' if is_dark else '#F1F5F9'}; border: 1px solid {border}; padding: 6px 10px; border-radius: 6px;">
                📊 <b>Evidence:</b> {evidence}
            </div>
        </div>
        """
        st.markdown(card_html, unsafe_allow_html=True)


def render_suggested_questions(questions: List[str], on_select_callback=None):
    """Render clickable question chips."""
    if not questions:
        return

    st.markdown("##### 💡 Suggested Next Inquiries")
    cols = st.columns(min(3, len(questions)))
    for idx, q in enumerate(questions):
        with cols[idx % len(cols)]:
            if st.button(f"🔍 {q}", key=f"chip_q_{idx}", width="stretch"):
                st.session_state["active_nav"] = "Ask Your Data"
                st.session_state["current_question_input"] = q
                st.rerun()
