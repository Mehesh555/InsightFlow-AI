"""
Interactive charts component and Custom Visualization Builder Modal.
Supports all 10 standard chart formats:
1. Bar Chart (Vertical)
2. Horizontal Bar Chart
3. Line Chart
4. Area Chart
5. Donut Chart
6. Pie Chart
7. Scatter Plot
8. Histogram
9. Box Plot
10. Heatmap
Includes @st.dialog modal for creating, live previewing, pinning, editing, and deleting visualizations,
alongside responsive card grids with interactive cross-filtering.
"""
from typing import List, Dict, Any, Optional, Union
import html
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from core.chart_builder import ChartBuilder
from core.validators import is_identifier_column
from utils.formatting import clean_column_name


# -----------------------------------------------------------------------------
# 1. Custom Visualization Builder Modal (@st.dialog)
# -----------------------------------------------------------------------------
@st.dialog("Create Custom Visualization", width="large")
def render_custom_visualization_dialog(df: pd.DataFrame, edit_idx: Optional[int] = None, is_dark: bool = True):
    """
    Centered modal dialog for creating or editing custom visualizations with live preview.
    Saves pinned visualizations to st.session_state["custom_visualizations"].
    """
    st.markdown(
        "<p style='color: #94A3B8; font-size: 0.9rem; margin-top: -8px; margin-bottom: 16px;'>"
        "Select dimensions, metrics, and aggregation functions from your dataset to craft tailored visualizations."
        "</p>",
        unsafe_allow_html=True
    )

    total_rows = len(df)
    all_cols = list(df.columns)
    num_cols = [
        c for c in df.select_dtypes(include=["number"]).columns
        if not is_identifier_column(df[c], str(c), total_rows)
    ]
    cat_cols = [
        c for c in df.select_dtypes(include=["object", "string", "category"]).columns
        if not is_identifier_column(df[c], str(c), total_rows)
    ]
    date_cols = list(df.select_dtypes(include=["datetime64"]).columns)

    # If editing, load previous config
    prev_config = {}
    if edit_idx is not None and "custom_visualizations" in st.session_state:
        custom_list = st.session_state["custom_visualizations"]
        if 0 <= edit_idx < len(custom_list):
            prev_config = custom_list[edit_idx].get("config", {})

    # Row 1: Chart Title & Visualization Format
    default_title = prev_config.get("title", "")
    chart_title_input = st.text_input(
        "Chart Title",
        value=default_title,
        placeholder="e.g. Total Revenue by Region, Mileage Distribution...",
        key="modal_chart_title"
    )

    format_labels = [
        "📊 Bar", "↔️ Horizontal Bar", "📈 Line", "📉 Area", "🍩 Donut",
        "🥧 Pie", "✨ Scatter", "📶 Histogram", "📦 Box Plot", "🔥 Heatmap"
    ]
    prev_fmt = prev_config.get("chart_type", "Bar")
    fmt_idx = 0
    for i, fl in enumerate(format_labels):
        if prev_fmt in fl:
            fmt_idx = i
            break

    st.markdown("<span style='font-size: 0.85rem; font-weight: 600; color: #94A3B8;'>Visualization Format</span>", unsafe_allow_html=True)
    selected_format_label = st.radio(
        "Visualization Format",
        options=format_labels,
        index=fmt_idx,
        horizontal=True,
        label_visibility="collapsed",
        key="modal_format_radio"
    )
    # Strip leading emoji to get canonical format
    selected_format = selected_format_label.split(" ", 1)[-1].strip()

    st.divider()

    # Row 2: Coordinate & Aggregation Controls
    col_x, col_y, col_agg = st.columns(3)

    with col_x:
        x_candidates = (date_cols + cat_cols + num_cols) if selected_format in ("Line", "Area") else (cat_cols + num_cols + all_cols)
        if not x_candidates:
            x_candidates = all_cols
        prev_x = prev_config.get("x_col", x_candidates[0] if x_candidates else "")
        x_idx = x_candidates.index(prev_x) if prev_x in x_candidates else 0
        x_col = st.selectbox("X-Axis / Category", options=x_candidates, index=x_idx, key="modal_x_col")

    with col_y:
        # For histograms or pure counts, Y can be optional
        y_options = ["Count of Records"] + num_cols
        prev_y = prev_config.get("y_col", y_options[1] if len(y_options) > 1 else y_options[0])
        y_idx = y_options.index(prev_y) if prev_y in y_options else 0
        y_col = st.selectbox("Y-Axis / Metric", options=y_options, index=y_idx, key="modal_y_col")

    with col_agg:
        agg_options = ["Sum", "Mean", "Median", "Count", "Minimum", "Maximum", "Distinct Count", "Standard Deviation"]
        prev_agg = prev_config.get("agg_func", "Sum")
        agg_idx = agg_options.index(prev_agg) if prev_agg in agg_options else 0
        agg_func = st.selectbox("Aggregation Function", options=agg_options, index=agg_idx, key="modal_agg_func")

    # Row 3: Optional Controls (Color, Sort, Top N, Labels, Legend, Axis Titles)
    with st.expander("⚙️ Optional Customization Controls", expanded=False):
        c_opt1, c_opt2, c_opt3 = st.columns(3)
        with c_opt1:
            color_candidates = ["None"] + [c for c in cat_cols if df[c].nunique() <= 10]
            prev_color = prev_config.get("color_col", "None")
            color_idx = color_candidates.index(prev_color) if prev_color in color_candidates else 0
            color_col = st.selectbox("Color / Grouping", options=color_candidates, index=color_idx, key="modal_color_col")
        with c_opt2:
            sort_options = ["Descending", "Ascending", "None"]
            prev_sort = prev_config.get("sort_order", "Descending")
            sort_idx = sort_options.index(prev_sort) if prev_sort in sort_options else 0
            sort_order = st.selectbox("Sort Order", options=sort_options, index=sort_idx, key="modal_sort_order")
        with c_opt3:
            top_options = [5, 10, 15, 20, "All"]
            prev_top = prev_config.get("top_n", 10)
            top_idx = top_options.index(prev_top) if prev_top in top_options else 1
            top_n = st.selectbox("Top N Categories", options=top_options, index=top_idx, key="modal_top_n")

        c_ax1, c_ax2 = st.columns(2)
        with c_ax1:
            modal_xtitle = st.text_input("X-Axis Title (Optional)", value=prev_config.get("x_title", ""), key="modal_xtitle")
        with c_ax2:
            modal_ytitle = st.text_input("Y-Axis Title (Optional)", value=prev_config.get("y_title", ""), key="modal_ytitle")

        c_lbl1, c_lbl2 = st.columns(2)
        with c_lbl1:
            modal_show_labels = st.toggle("Show Data Labels", value=prev_config.get("show_labels", False), key="modal_show_labels")
        with c_lbl2:
            modal_show_legend = st.toggle("Show Legend", value=prev_config.get("show_legend", True), key="modal_show_legend")

    # Dynamic default title if blank
    effective_title = chart_title_input.strip()
    if not effective_title:
        if y_col != "Count of Records":
            effective_title = f"{agg_func} of {clean_column_name(y_col)} by {clean_column_name(x_col)}"
        else:
            effective_title = f"Record Count by {clean_column_name(x_col)}"

    # -------------------------------------------------------------------------
    # Live Preview Section
    # -------------------------------------------------------------------------
    st.markdown("##### 👁️ Live Chart Preview")
    preview_placeholder = st.container()

    sort_code = "desc" if sort_order == "Descending" else ("asc" if sort_order == "Ascending" else "none")
    top_code = None if top_n == "All" else top_n
    agg_code = agg_func.lower()
    if agg_code == "average":
        agg_code = "mean"

    fig = None
    validation_status = "✅ Valid Configuration"
    validation_color = "#10B981"
    num_categories = df[x_col].nunique() if x_col in df.columns else 0

    try:
        fig = ChartBuilder.build_custom_chart(
            df=df,
            chart_type=selected_format,
            x_col=x_col,
            y_col=None if y_col == "Count of Records" else y_col,
            agg_func=agg_code,
            color_col=None if color_col == "None" else color_col,
            sort_order=sort_code,
            top_n=top_code or 15,
            title=effective_title,
            x_title=modal_xtitle or None,
            y_title=modal_ytitle or None,
            show_labels=modal_show_labels,
            show_legend=modal_show_legend,
            is_dark=is_dark
        )
    except Exception as e:
        validation_status = f"⚠️ Config Notice: {str(e)}"
        validation_color = "#F59E0B"

    with preview_placeholder:
        # Telemetry pills
        st.markdown(
            f"""
            <div style="display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 8px;">
                <span style="background: rgba(99, 102, 241, 0.15); color: #818CF8; border: 1px solid rgba(99, 102, 241, 0.3); font-size: 0.72rem; font-weight: 600; padding: 2px 8px; border-radius: 4px;">
                    Format: {selected_format}
                </span>
                <span style="background: rgba(6, 182, 212, 0.15); color: #22D3EE; border: 1px solid rgba(6, 182, 212, 0.3); font-size: 0.72rem; font-weight: 600; padding: 2px 8px; border-radius: 4px;">
                    Aggregation: {agg_func}
                </span>
                <span style="background: rgba(148, 163, 184, 0.15); color: #94A3B8; border: 1px solid rgba(148, 163, 184, 0.3); font-size: 0.72rem; font-weight: 600; padding: 2px 8px; border-radius: 4px;">
                    Categories: {num_categories:,}
                </span>
                <span style="background: rgba(16, 185, 129, 0.15); color: {validation_color}; border: 1px solid {validation_color}44; font-size: 0.72rem; font-weight: 600; padding: 2px 8px; border-radius: 4px;">
                    {validation_status}
                </span>
            </div>
            """,
            unsafe_allow_html=True
        )

        if fig:
            fig.update_layout(title=None, margin=dict(l=35, r=25, t=25, b=35), height=340)
            st.plotly_chart(fig, width="stretch", key="modal_live_chart_preview")

    # -------------------------------------------------------------------------
    # Modal Action Buttons
    # -------------------------------------------------------------------------
    btn_col1, btn_col2 = st.columns([1, 1])

    with btn_col1:
        if st.button("Cancel", width="stretch", key="modal_cancel_btn"):
            st.rerun()

    with btn_col2:
        pin_label = "Update Visualization" if edit_idx is not None else "📌 Pin Visualization"
        if st.button(pin_label, type="primary", width="stretch", key="modal_pin_btn"):
            if "custom_visualizations" not in st.session_state:
                st.session_state["custom_visualizations"] = []

            new_item = {
                "id": f"custom_{int(pd.Timestamp.now().timestamp())}",
                "title": effective_title,
                "type": f"{selected_format} Chart",
                "rationale": f"Custom visual: {agg_func} of {clean_column_name(y_col)} along {clean_column_name(x_col)}.",
                "columns": [x_col] + ([y_col] if y_col != "Count of Records" else []),
                "config": {
                    "title": effective_title,
                    "chart_type": selected_format,
                    "x_col": x_col,
                    "y_col": y_col,
                    "agg_func": agg_func,
                    "color_col": color_col,
                    "sort_order": sort_order,
                    "top_n": top_n,
                    "x_title": modal_xtitle,
                    "y_title": modal_ytitle,
                    "show_labels": modal_show_labels,
                    "show_legend": modal_show_legend
                }
            }

            if edit_idx is not None and 0 <= edit_idx < len(st.session_state["custom_visualizations"]):
                st.session_state["custom_visualizations"][edit_idx] = new_item
            else:
                st.session_state["custom_visualizations"].append(new_item)

            st.toast("✅ Visualization successfully pinned to Dashboard!", icon="📌")
            st.rerun()


# -----------------------------------------------------------------------------
# 2. Responsive Visualization Card Grid with Cross-Filtering
# -----------------------------------------------------------------------------
def render_chart_grid(
    charts: List[Dict[str, Any]],
    is_dark: bool = True,
    allow_custom_actions: bool = False,
    key_prefix: str = "rec",
    df_for_custom: Optional[pd.DataFrame] = None
):
    """
    Render charts in responsive 2-column SaaS cards with action controls
    (Edit, Delete) and interactive cross-filtering on point click.
    """
    if not charts:
        st.info("No visualizations available for the current selection.")
        return

    # Two-column grid
    for i in range(0, len(charts), 2):
        row_charts = charts[i:i + 2]
        cols = st.columns(len(row_charts))

        for idx, chart_item in enumerate(row_charts):
            chart_idx = i + idx
            with cols[idx]:
                raw_title = chart_item.get("title")
                if not raw_title or str(raw_title).strip().lower() in ("undefined", "none", "null", "") or "undefined" in str(raw_title).lower():
                    cols_used = chart_item.get("columns", [])
                    if cols_used and len(cols_used) >= 2:
                        title = f"{clean_column_name(cols_used[1])} by {clean_column_name(cols_used[0])}"
                    elif cols_used:
                        title = f"Distribution of {clean_column_name(cols_used[0])}"
                    else:
                        title = f"{chart_item.get('type', 'Visual')} Analysis"
                else:
                    title = str(raw_title).strip()

                rationale = chart_item.get("rationale", "")
                chart_type = chart_item.get("type", "Chart")
                if not chart_type or str(chart_type).strip().lower() in ("undefined", "none", ""):
                    chart_type = "Chart"
                fig = chart_item.get("figure")

                # If figure not pre-rendered (e.g. pinned custom chart), generate it on the fly
                if fig is None and df_for_custom is not None and "config" in chart_item:
                    cfg = chart_item["config"]
                    agg_code = cfg.get("agg_func", "sum").lower()
                    if agg_code == "average":
                        agg_code = "mean"
                    sort_code = "desc" if cfg.get("sort_order") == "Descending" else ("asc" if cfg.get("sort_order") == "Ascending" else "none")
                    top_code = None if cfg.get("top_n") == "All" else cfg.get("top_n", 10)
                    y_val = None if cfg.get("y_col") == "Count of Records" else cfg.get("y_col")
                    c_val = None if cfg.get("color_col") == "None" else cfg.get("color_col")

                    fig = ChartBuilder.build_custom_chart(
                        df=df_for_custom,
                        chart_type=cfg.get("chart_type", "Bar"),
                        x_col=cfg.get("x_col", df_for_custom.columns[0]),
                        y_col=y_val,
                        agg_func=agg_code,
                        color_col=c_val,
                        sort_order=sort_code,
                        top_n=top_code or 10,
                        title=title,
                        x_title=cfg.get("x_title"),
                        y_title=cfg.get("y_title"),
                        show_labels=cfg.get("show_labels", False),
                        show_legend=cfg.get("show_legend", True),
                        is_dark=is_dark
                    )

                # Card Header Bar (SaaS card aesthetic)
                if allow_custom_actions:
                    card_header_col, action_col = st.columns([3.2, 1.8])
                else:
                    card_header_col, action_col = st.columns([4.2, 0.8])
                with card_header_col:
                    st.markdown(
                        f"""
                        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 2px;">
                            <span style="font-size: 0.95rem; font-weight: 700; color: #F8FAFC;">{html.escape(title)}</span>
                            <span style="background: rgba(99, 102, 241, 0.15); color: #818CF8; border: 1px solid rgba(99, 102, 241, 0.3); font-size: 0.65rem; font-weight: 700; padding: 2px 6px; border-radius: 4px; text-transform: uppercase;">
                                {html.escape(chart_type)}
                            </span>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                    if rationale:
                        st.caption(f"💡 {rationale}")

                # Optional Edit / Delete / Export buttons for pinned custom charts
                with action_col:
                    if allow_custom_actions:
                        act_c1, act_c2, act_c3 = st.columns(3)
                        with act_c1:
                            if st.button("✏️", key=f"edit_chart_{key_prefix}_{chart_idx}", help="Edit Visualization"):
                                st.session_state["edit_custom_idx"] = chart_idx
                                st.rerun()
                        with act_c2:
                            if st.button("🗑️", key=f"del_chart_{key_prefix}_{chart_idx}", help="Delete Visualization"):
                                if "custom_visualizations" in st.session_state:
                                    st.session_state["custom_visualizations"].pop(chart_idx)
                                    st.rerun()
                        with act_c3:
                            if fig is not None:
                                html_str = fig.to_html(include_plotlyjs="cdn")
                                st.download_button(
                                    "📥",
                                    data=html_str,
                                    file_name=f"chart_{chart_idx}.html",
                                    mime="text/html",
                                    key=f"dl_chart_{key_prefix}_{chart_idx}",
                                    help="Download Chart HTML"
                                )

                # Render Plotly interactive chart with on_select cross-filtering
                if fig:
                    fig.update_layout(title=None, margin=dict(l=40, r=20, t=20, b=40))
                    chart_key = f"{key_prefix}_chart_{chart_item.get('id', chart_idx)}"

                    event = st.plotly_chart(
                        fig,
                        width="stretch",
                        key=chart_key,
                        on_select="rerun",
                        selection_mode=["points"]
                    )

                    # Cross-filtering detection
                    if event and hasattr(event, "selection") and event.selection:
                        points = event.selection.get("points", [])
                        if points and len(points) > 0:
                            clicked_pt = points[0]
                            # Attempt to get category name from point
                            cat_val = clicked_pt.get("x") or clicked_pt.get("label") or clicked_pt.get("customdata")
                            cols_used = chart_item.get("columns", [])
                            dim_col = cols_used[0] if cols_used else None

                            if cat_val is not None and dim_col is not None:
                                current_cf = st.session_state.get("cross_filter")
                                if current_cf and current_cf.get("column") == dim_col and current_cf.get("value") == cat_val:
                                    # Toggle off if clicked same point
                                    del st.session_state["cross_filter"]
                                else:
                                    st.session_state["cross_filter"] = {
                                        "column": dim_col,
                                        "value": cat_val,
                                        "chart_title": title
                                    }
                                st.rerun()


# -----------------------------------------------------------------------------
# 3. Custom Visualization Studio (Dedicated Workspace)
# -----------------------------------------------------------------------------
def render_custom_chart_builder(df: pd.DataFrame, is_dark: bool = True):
    """Full-page Custom Dashboard Studio workspace with inline workbench, live preview, pinned gallery, and exports."""
    # Check dialog triggers
    if st.session_state.get("open_custom_vis_dialog"):
        st.session_state["open_custom_vis_dialog"] = False
        render_custom_visualization_dialog(df, is_dark=is_dark)

    if "edit_custom_idx" in st.session_state and st.session_state["edit_custom_idx"] is not None:
        idx_to_edit = st.session_state.pop("edit_custom_idx")
        render_custom_visualization_dialog(df, edit_idx=idx_to_edit, is_dark=is_dark)

    st.markdown("### 🛠️ Custom Dashboard Studio")
    st.markdown(
        "<p style='color: #94A3B8; font-size: 0.95rem; margin-top: -8px; margin-bottom: 20px;'>"
        "Build, customize, pin, and manage tailored visualizations directly from your active dataset."
        "</p>",
        unsafe_allow_html=True
    )

    tab_studio, tab_gallery = st.tabs(["🎨 Studio Workbench", "📌 Pinned Visualizations Gallery"])

    with tab_studio:
        total_rows = len(df)
        all_cols = list(df.columns)
        num_cols = [
            c for c in df.select_dtypes(include=["number"]).columns
            if not is_identifier_column(df[c], str(c), total_rows)
        ]
        cat_cols = [
            c for c in df.select_dtypes(include=["object", "string", "category"]).columns
            if not is_identifier_column(df[c], str(c), total_rows)
        ]
        date_cols = list(df.select_dtypes(include=["datetime64"]).columns)

        col_controls, col_preview = st.columns([1.1, 1.4], gap="large")

        with col_controls:
            st.markdown("##### ⚙️ Visualization Settings")

            wb_title = st.text_input(
                "Chart Title",
                value="",
                placeholder="e.g. Sales by Region, Mileage Distribution...",
                key="wb_chart_title"
            )

            wb_format_labels = [
                "📊 Bar Chart", "↔️ Horizontal Bar", "📈 Line Chart", "📉 Area Chart", "🍩 Donut Chart",
                "🥧 Pie Chart", "✨ Scatter Plot", "📶 Histogram", "📦 Box Plot", "🔥 Heatmap"
            ]
            wb_format_label = st.selectbox(
                "Visualization Format (10 Available)",
                options=wb_format_labels,
                index=0,
                key="wb_format_select"
            )
            wb_format = wb_format_label.split(" ", 1)[-1].replace("Chart", "").strip()

            c_x, c_y = st.columns(2)
            with c_x:
                wb_x_cand = (date_cols + cat_cols + num_cols) if wb_format in ("Line", "Area") else (cat_cols + num_cols + all_cols)
                if not wb_x_cand:
                    wb_x_cand = all_cols
                wb_x = st.selectbox("X-Axis / Category", options=wb_x_cand, index=0, key="wb_x_col")

            with c_y:
                wb_y_opts = ["Count of Records"] + num_cols
                wb_y_default_idx = 1 if len(wb_y_opts) > 1 and wb_format not in ("Histogram", "Heatmap") else 0
                wb_y = st.selectbox("Y-Axis / Metric", options=wb_y_opts, index=wb_y_default_idx, key="wb_y_col")

            wb_agg_opts = ["Sum", "Mean", "Median", "Count", "Minimum", "Maximum", "Distinct Count", "Standard Deviation"]
            wb_agg = st.selectbox("Aggregation Method (8 Methods)", options=wb_agg_opts, index=0, key="wb_agg_func")

            with st.expander("🎨 Advanced Formatting & Slicing", expanded=False):
                wb_color_cands = ["None"] + [c for c in cat_cols if df[c].nunique() <= 10]
                wb_color = st.selectbox("Color / Grouping Dimension", options=wb_color_cands, index=0, key="wb_color_col")

                c_s1, c_s2 = st.columns(2)
                with c_s1:
                    wb_sort = st.selectbox("Sort Order", options=["Descending", "Ascending", "None"], index=0, key="wb_sort_order")
                with c_s2:
                    wb_top = st.selectbox("Top N Items", options=[5, 10, 15, 20, "All"], index=1, key="wb_top_n")

                c_ax1, c_ax2 = st.columns(2)
                with c_ax1:
                    wb_xtitle = st.text_input("X-Axis Title (Optional)", key="wb_xtitle")
                with c_ax2:
                    wb_ytitle = st.text_input("Y-Axis Title (Optional)", key="wb_ytitle")

                c_lbl1, c_lbl2 = st.columns(2)
                with c_lbl1:
                    wb_show_labels = st.toggle("Show Data Labels", value=False, key="wb_show_labels")
                with c_lbl2:
                    wb_show_legend = st.toggle("Show Legend", value=True, key="wb_show_legend")

            # Calculate effective title
            effective_wb_title = wb_title.strip()
            if not effective_wb_title:
                if wb_y != "Count of Records":
                    effective_wb_title = f"{wb_agg} of {clean_column_name(wb_y)} by {clean_column_name(wb_x)}"
                else:
                    effective_wb_title = f"Count of Records by {clean_column_name(wb_x)}"

        with col_preview:
            st.markdown("##### 👁️ Live Interactive Preview")

            sort_code = "desc" if wb_sort == "Descending" else ("asc" if wb_sort == "Ascending" else "none")
            top_code = None if wb_top == "All" else wb_top
            fig_wb = None
            wb_status = "✅ Valid Configuration"
            wb_status_color = "#10B981"

            try:
                fig_wb = ChartBuilder.build_custom_chart(
                    df=df,
                    chart_type=wb_format,
                    x_col=wb_x,
                    y_col=None if wb_y == "Count of Records" else wb_y,
                    agg_func=wb_agg,
                    color_col=None if wb_color == "None" else wb_color,
                    sort_order=sort_code,
                    top_n=top_code or 15,
                    title=effective_wb_title,
                    x_title=wb_xtitle or None,
                    y_title=wb_ytitle or None,
                    show_labels=wb_show_labels,
                    show_legend=wb_show_legend,
                    is_dark=is_dark
                )
            except Exception as e:
                wb_status = f"⚠️ Config Notice: {str(e)}"
                wb_status_color = "#F59E0B"

            # Telemetry status strip
            st.markdown(
                f"""
                <div style="display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 10px;">
                    <span style="background: rgba(99, 102, 241, 0.15); color: #818CF8; border: 1px solid rgba(99, 102, 241, 0.3); font-size: 0.72rem; font-weight: 600; padding: 2px 8px; border-radius: 4px;">
                        Format: {wb_format}
                    </span>
                    <span style="background: rgba(6, 182, 212, 0.15); color: #22D3EE; border: 1px solid rgba(6, 182, 212, 0.3); font-size: 0.72rem; font-weight: 600; padding: 2px 8px; border-radius: 4px;">
                        Agg: {wb_agg}
                    </span>
                    <span style="background: rgba(16, 185, 129, 0.15); color: {wb_status_color}; border: 1px solid {wb_status_color}44; font-size: 0.72rem; font-weight: 600; padding: 2px 8px; border-radius: 4px;">
                        {wb_status}
                    </span>
                </div>
                """,
                unsafe_allow_html=True
            )

            if fig_wb:
                fig_wb.update_layout(title=None, margin=dict(l=35, r=25, t=25, b=35), height=380)
                st.plotly_chart(fig_wb, width="stretch", key="wb_live_preview_chart")

                b_c1, b_c2 = st.columns(2)
                with b_c1:
                    if st.button("📌 Pin to Executive Dashboard", type="primary", width="stretch", key="wb_pin_btn"):
                        if "custom_visualizations" not in st.session_state:
                            st.session_state["custom_visualizations"] = []
                        st.session_state["custom_visualizations"].append({
                            "id": f"custom_{int(pd.Timestamp.now().timestamp())}",
                            "title": effective_wb_title,
                            "type": f"{wb_format} Chart",
                            "rationale": f"Custom visual: {wb_agg} of {clean_column_name(wb_y)} by {clean_column_name(wb_x)}.",
                            "columns": [wb_x] + ([wb_y] if wb_y != "Count of Records" else []),
                            "config": {
                                "title": effective_wb_title,
                                "chart_type": wb_format,
                                "x_col": wb_x,
                                "y_col": wb_y,
                                "agg_func": wb_agg,
                                "color_col": wb_color,
                                "sort_order": wb_sort,
                                "top_n": wb_top,
                                "x_title": wb_xtitle,
                                "y_title": wb_ytitle,
                                "show_labels": wb_show_labels,
                                "show_legend": wb_show_legend
                            }
                        })
                        st.toast("✅ Visualization successfully pinned to Executive Dashboard!", icon="📌")
                        st.rerun()

                with b_c2:
                    wb_html = fig_wb.to_html(include_plotlyjs="cdn")
                    st.download_button(
                        "📥 Download Chart (HTML)",
                        data=wb_html,
                        file_name=f"{effective_wb_title.lower().replace(' ', '_')}.html",
                        mime="text/html",
                        width="stretch",
                        key="wb_download_btn"
                    )

    with tab_gallery:
        pinned = st.session_state.get("custom_visualizations", [])
        if pinned:
            st.markdown(f"##### 📌 Pinned Visualizations ({len(pinned)} active)")
            render_chart_grid(
                pinned,
                is_dark=is_dark,
                allow_custom_actions=True,
                key_prefix="studio_tab_pinned",
                df_for_custom=df
            )
        else:
            st.info("No custom visualizations have been pinned yet. Configure and pin a chart using the **🎨 Studio Workbench** tab!")
