"""
Explore Data View.
Provides searchable, sortable data table, dynamic filtering, column selection,
CSV download, and custom visual studio.
"""
import streamlit as st
import pandas as pd

from components.filters import render_filter_bar
from components.charts import render_custom_chart_builder
from core.export_manager import ExportManager
from utils.formatting import clean_column_name


def render_explore_view(is_dark: bool = True):
    """Render interactive data explorer and visual slice studio."""
    if "active_df" not in st.session_state or "metadata" not in st.session_state:
        st.info("No active dataset loaded. Please upload or load a sample dataset first.")
        return

    active_df = st.session_state["active_df"]

    st.markdown("### 🔎 Interactive Data Explorer")
    st.write(
        "Inspect granular records, filter across multiple dimensions, isolate column subsets, "
        "and author custom charts directly from the active view."
    )

    # 1. Filter Bar
    filtered_df, filter_count, filter_descs = render_filter_bar(active_df, is_dark=is_dark)

    tab_table, tab_custom_chart = st.tabs(["📑 Filtered Records Table", "📊 Custom Chart Studio"])

    # ---------------- TAB 1: DATA TABLE ----------------
    with tab_table:
        # Search & Column Selector
        c_search, c_cols = st.columns([2, 3])
        with c_search:
            search_query = st.text_input("🔍 Quick Text Search", placeholder="Type keyword to filter across text columns...", key="explore_search_input")

        # Apply search if entered
        display_df = filtered_df
        if search_query and search_query.strip():
            q = search_query.strip().lower()
            text_cols = display_df.select_dtypes(include=["object", "string"]).columns
            if len(text_cols) > 0:
                mask = display_df[text_cols].astype(str).apply(lambda col: col.str.lower().str.contains(q, regex=False)).any(axis=1)
                display_df = display_df[mask]

        all_columns = list(display_df.columns)
        with c_cols:
            selected_columns = st.multiselect(
                "Visible Columns",
                options=all_columns,
                default=all_columns[:min(8, len(all_columns))],
                key="explore_col_selector"
            )

        # Telemetry line
        cols_to_show = selected_columns if selected_columns else all_columns
        st.caption(f"Displaying **{len(display_df):,}** of **{len(active_df):,}** active rows | **{len(cols_to_show)}** columns selected")

        # Interactive Table
        st.dataframe(
            display_df[cols_to_show],
            width="stretch",
            height=450
        )

        # Download buttons
        col_dl1, col_dl2 = st.columns([1, 4])
        with col_dl1:
            csv_bytes = ExportManager.generate_csv_bytes(display_df[cols_to_show])
            st.download_button(
                label="📥 Download View as CSV",
                data=csv_bytes,
                file_name=f"filtered_data_{len(display_df)}_rows.csv",
                mime="text/csv",
                width="stretch",
                key="download_filtered_csv_btn"
            )

    # ---------------- TAB 2: CUSTOM CHART STUDIO ----------------
    with tab_custom_chart:
        render_custom_chart_builder(filtered_df, is_dark=is_dark)
