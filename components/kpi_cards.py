"""
KPI Cards visual component.
Renders responsive cards with formatted values, deltas, and transparent formulas.
Safe from raw HTML escaping bugs and markdown code-block indentation issues.
"""
from typing import List, Dict, Any
import html
import streamlit as st
from utils.formatting import clean_column_name


def build_kpi_card_html(kpi: Any, is_dark: bool = True) -> str:
    """Build sanitized HTML string for a single KPI card, guaranteed to have no 4-space markdown indentations."""
    if hasattr(kpi, "to_dict"):
        kpi_dict = kpi.to_dict()
    elif isinstance(kpi, dict):
        kpi_dict = kpi
    elif hasattr(kpi, "__dict__"):
        kpi_dict = vars(kpi)
    else:
        kpi_dict = {}

    title = html.escape(str(kpi_dict.get("title", "Metric")))
    val = html.escape(str(kpi_dict.get("value", "N/A")))
    delta = kpi_dict.get("delta")
    delta_label = html.escape(str(kpi_dict.get("delta_label", "vs prior period")))
    explanation = html.escape(str(kpi_dict.get("explanation", "")))
    calc_method = html.escape(str(kpi_dict.get("calculation_method", "")))
    delta_raw = kpi_dict.get("delta_raw")
    agg_type = html.escape(str(kpi_dict.get("aggregation_type", "METRIC")).upper())

    # SaaS Design System colors
    card_bg = "#111A2D" if is_dark else "#FFFFFF"
    border_color = "#202B42" if is_dark else "rgba(148, 163, 184, 0.3)"
    title_color = "#94A3B8" if is_dark else "#64748B"
    val_color = "#F8FAFC" if is_dark else "#0F172A"

    # Aggregation badge color palette
    agg_bg = "rgba(99, 102, 241, 0.15)" if is_dark else "rgba(99, 102, 241, 0.1)"
    agg_color = "#818CF8" if is_dark else "#4F46E5"
    agg_border = "rgba(99, 102, 241, 0.3)" if is_dark else "rgba(99, 102, 241, 0.2)"

    calc_html = f'<div style="font-family: monospace; font-size: 0.68rem; color: #818CF8; margin-top: 4px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">📐 {calc_method}</div>' if calc_method else ''

    if delta:
        is_pos = (delta_raw is not None and delta_raw > 0) or str(delta).startswith("+")
        badge_bg = "rgba(16, 185, 129, 0.15)" if is_pos else "rgba(239, 68, 68, 0.15)"
        badge_color = "#34D399" if is_pos else "#F87171"
        badge_border = "rgba(16, 185, 129, 0.3)" if is_pos else "rgba(239, 68, 68, 0.3)"
        arrow = "▲" if is_pos else "▼"
        delta_clean = html.escape(str(delta))
        comparison_html = (
            f'<div style="display: inline-block; background: {badge_bg}; color: {badge_color}; border: 1px solid {badge_border}; '
            f'font-size: 0.72rem; font-weight: 600; padding: 2px 8px; border-radius: 9999px; margin-top: 6px;">'
            f'{arrow} {delta_clean} <span style="opacity: 0.85; font-weight: normal; margin-left: 2px;">{delta_label}</span></div>'
        )
    else:
        comparison_html = (
            f'<div style="display: inline-block; background: rgba(148, 163, 184, 0.1); color: #94A3B8; border: 1px solid rgba(148, 163, 184, 0.2); '
            f'font-size: 0.72rem; font-weight: 500; padding: 2px 8px; border-radius: 9999px; margin-top: 6px;">'
            f'— Baseline period</div>'
        )

    # Clean unindented HTML prevents CommonMark from turning lines into <pre><code> blocks
    return (
        f'<div style="background: {card_bg}; border: 1px solid {border_color}; border-radius: 12px; '
        f'padding: 16px 18px; margin-bottom: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.15); '
        f'min-height: 145px; display: flex; flex-direction: column; justify-content: space-between; '
        f'transition: transform 0.2s ease, border-color 0.2s ease;">'
        f'<div>'
        f'<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">'
        f'<span style="color: {title_color}; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; '
        f'letter-spacing: 0.05em;">{title}</span>'
        f'<span style="background: {agg_bg}; color: {agg_color}; border: 1px solid {agg_border}; '
        f'font-size: 0.65rem; font-weight: 700; padding: 1px 6px; border-radius: 4px; text-transform: uppercase; '
        f'letter-spacing: 0.05em;">{agg_type}</span>'
        f'</div>'
        f'<div style="color: {val_color}; font-size: 1.65rem; font-weight: 700; line-height: 1.2; word-break: break-word;">{val}</div>'
        f'{comparison_html}'
        f'</div>'
        f'<div style="color: {title_color}; font-size: 0.73rem; line-height: 1.35; margin-top: 8px; border-top: 1px solid rgba(148, 163, 184, 0.1); padding-top: 6px;">'
        f'{explanation}'
        f'{calc_html}'
        f'</div>'
        f'</div>'
    )


def render_kpi_grid(kpis: List[Dict[str, Any]], is_dark: bool = True):
    """Render a responsive grid of KPI cards."""
    if not kpis:
        st.info("No KPI metrics available for the current selection.")
        return

    # Use 4 columns per row
    cols_per_row = 4
    for i in range(0, len(kpis), cols_per_row):
        row_kpis = kpis[i:i + cols_per_row]
        cols = st.columns(len(row_kpis))

        for idx, kpi in enumerate(row_kpis):
            with cols[idx]:
                card_html = build_kpi_card_html(kpi, is_dark=is_dark)
                st.markdown(card_html, unsafe_allow_html=True)
