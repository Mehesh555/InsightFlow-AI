"""
Dynamic filter bar component.
Extracts available dimensions, provides interactive controls, and filters the active dataset.
Filters out identifiers to prevent cluttered multi-selects.
"""
from typing import Tuple, Dict, Any, List
import pandas as pd
import streamlit as st
from utils.formatting import clean_column_name
from core.validators import is_identifier_column, is_ignorable_numeric_measure


def render_filter_bar(df: pd.DataFrame, is_dark: bool = True) -> Tuple[pd.DataFrame, int, List[str]]:
    """
    Render dynamic filter bar and apply filters and cross-filters to DataFrame.
    Returns: (filtered_df, active_filters_count, list_of_filter_descriptions)
    """
    if df is None or df.empty:
        return df, 0, []

    filtered_df = df.copy()
    active_filters: List[str] = []
    total_rows = len(df)

    # 1. Apply Cross-Filter if active
    cross_filter = st.session_state.get("cross_filter")
    if cross_filter and isinstance(cross_filter, dict):
        cf_col = cross_filter.get("column")
        cf_val = cross_filter.get("value")
        if cf_col and cf_col in filtered_df.columns and cf_val is not None:
            filtered_df = filtered_df[filtered_df[cf_col].astype(str) == str(cf_val)]
            active_filters.append(f"Cross-Filter ({clean_column_name(cf_col)} = {cf_val})")

            # Render Cross-Filter Banner
            cf_col1, cf_col2 = st.columns([5, 1])
            with cf_col1:
                st.markdown(
                    f"""
                    <div style="background: rgba(99, 102, 241, 0.18); border: 1px solid rgba(99, 102, 241, 0.4); border-radius: 8px; padding: 8px 14px; margin-bottom: 8px; display: flex; align-items: center; gap: 8px;">
                        <span style="font-size: 1rem;">🎯</span>
                        <span style="font-size: 0.88rem; color: #F8FAFC; font-weight: 600;">
                            Interactive Cross-Filter Active:
                        </span>
                        <span style="background: rgba(6, 182, 212, 0.2); color: #22D3EE; font-weight: 700; font-size: 0.85rem; padding: 2px 8px; border-radius: 4px;">
                            {clean_column_name(cf_col)}: {cf_val}
                        </span>
                        <span style="color: #94A3B8; font-size: 0.8rem;">
                            ({len(filtered_df):,} matching rows)
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            with cf_col2:
                if st.button("✖ Clear Filter", key="clear_cross_filter_btn", width="stretch"):
                    del st.session_state["cross_filter"]
                    st.rerun()

    datetime_cols = df.select_dtypes(include=["datetime64"]).columns.tolist()
    raw_categorical = df.select_dtypes(include=["object", "string", "category"]).columns.tolist()
    raw_numeric = df.select_dtypes(include=["number"]).columns.tolist()

    # Filter out identifiers and non-measure columns
    usable_cats = [
        c for c in raw_categorical
        if not is_identifier_column(df[c], str(c), total_rows) and 2 <= df[c].nunique() <= 50
    ]
    usable_numeric = [
        c for c in raw_numeric
        if not is_identifier_column(df[c], str(c), total_rows) and not is_ignorable_numeric_measure(df[c], str(c)) and df[c].nunique() > 5
    ]

    with st.expander(f"🔍 Global Dataset Slicers ({len(active_filters)} active)", expanded=st.session_state.get("filters_expanded", False)):
        action_c1, action_c2, col_info = st.columns([1.2, 1.2, 4])
        with action_c1:
            if st.button("Apply Filters", type="primary", key="apply_filters_btn", width="stretch"):
                st.session_state["filters_expanded"] = True
                st.rerun()
        with action_c2:
            if st.button("Reset Filters", key="reset_filters_btn", width="stretch"):
                keys_to_clear = [k for k in st.session_state.keys() if k.startswith("flt_")]
                for k in keys_to_clear:
                    del st.session_state[k]
                if "cross_filter" in st.session_state:
                    del st.session_state["cross_filter"]
                st.session_state["filters_expanded"] = True
                st.rerun()

        filter_cols = st.columns(min(4, max(1, (1 if datetime_cols else 0) + min(2, len(usable_cats)) + min(1, len(usable_numeric)))))
        curr_col_idx = 0

        # 1. Date Range Filter
        if datetime_cols:
            date_col = datetime_cols[0]
            valid_dates = df[date_col].dropna()
            if not valid_dates.empty:
                min_d = valid_dates.min().date()
                max_d = valid_dates.max().date()
                if min_d < max_d:
                    with filter_cols[curr_col_idx % len(filter_cols)]:
                        selected_dates = st.date_input(
                            f"Date: {clean_column_name(date_col)}",
                            value=(min_d, max_d),
                            min_value=min_d,
                            max_value=max_d,
                            key=f"flt_date_{date_col}"
                        )
                        if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
                            start_d, end_d = selected_dates
                            mask = (filtered_df[date_col].dt.date >= start_d) & (filtered_df[date_col].dt.date <= end_d)
                            filtered_df = filtered_df[mask]
                            if start_d > min_d or end_d < max_d:
                                active_filters.append(f"{clean_column_name(date_col)}: {start_d} to {end_d}")
                    curr_col_idx += 1

        # 2. Categorical Filters (up to 2 clean dimensions)
        for cat in usable_cats[:2]:
            unique_vals = sorted([str(x) for x in df[cat].dropna().unique() if str(x).strip()])
            if 1 < len(unique_vals) <= 50:
                with filter_cols[curr_col_idx % len(filter_cols)]:
                    selected_cats = st.multiselect(
                        f"Filter {clean_column_name(cat)}",
                        options=unique_vals,
                        default=[],
                        key=f"flt_cat_{cat}"
                    )
                    if selected_cats:
                        filtered_df = filtered_df[filtered_df[cat].astype(str).isin(selected_cats)]
                        active_filters.append(f"{clean_column_name(cat)}: {', '.join(selected_cats[:2])}{'...' if len(selected_cats) > 2 else ''}")
                curr_col_idx += 1

        # 3. Numeric Slider Filter
        if usable_numeric:
            num_col = usable_numeric[0]
            s = df[num_col].dropna()
            min_v = float(s.min())
            max_v = float(s.max())
            if min_v < max_v:
                with filter_cols[curr_col_idx % len(filter_cols)]:
                    val_range = st.slider(
                        f"Range: {clean_column_name(num_col)}",
                        min_value=min_v,
                        max_value=max_v,
                        value=(min_v, max_v),
                        key=f"flt_num_{num_col}"
                    )
                    if val_range[0] > min_v or val_range[1] < max_v:
                        filtered_df = filtered_df[(filtered_df[num_col] >= val_range[0]) & (filtered_df[num_col] <= val_range[1])]
                        active_filters.append(f"{clean_column_name(num_col)}: [{val_range[0]:.1f} - {val_range[1]:.1f}]")
                curr_col_idx += 1

        # Summary of Active Filter State
        if active_filters:
            pct_remaining = (len(filtered_df) / len(df) * 100.0) if len(df) > 0 else 0.0
            if len(filtered_df) == 0:
                st.markdown(
                    "<div style='font-size: 0.85rem; color: #EF4444; margin-top: 8px; font-weight: 600;'>"
                    "⚠️ <b>Zero records match the current filter selection! Click 'Reset Filters' above to restore data.</b>"
                    "</div>",
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    f"<div style='font-size: 0.85rem; color: #818CF8; margin-top: 8px;'>"
                    f"<b>Active Filters ({len(active_filters)}):</b> {' | '.join(active_filters)} — "
                    f"<b>Showing {len(filtered_df):,} of {len(df):,} rows ({pct_remaining:.1f}%)</b>"
                    f"</div>",
                    unsafe_allow_html=True
                )

    return filtered_df, len(active_filters), active_filters
