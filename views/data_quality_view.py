"""
Data Quality and Interactive Cleaning Studio View.
Inspects data health, displays quality score, detects anomalies,
and provides reversible, previewable transformations with session history.
"""
from datetime import datetime
import streamlit as st
import pandas as pd

from agents.quality_agent import QualityAgent
from agents.orchestrator import AgentOrchestrator
from utils.formatting import clean_column_name, format_number


def render_data_quality_view(orchestrator: AgentOrchestrator, is_dark: bool = True):
    """Render comprehensive data quality diagnostics and remediation studio."""
    if "active_df" not in st.session_state or "metadata" not in st.session_state:
        st.info("No active dataset loaded. Please upload a dataset first.")
        return

    active_df = st.session_state["active_df"]
    raw_df = st.session_state.get("raw_df", active_df)

    # Re-evaluate quality on active dataframe
    qual_agent = QualityAgent(active_df)
    quality = qual_agent.run()
    q_score = quality.get("quality_score", 100.0)

    st.markdown("### 🛡️ Data Quality & Remediation Studio")
    st.write(
        "Autonomous diagnostics inspect missingness, duplicate observations, constant dimensions, "
        "and statistical outliers. Apply non-destructive, reversible transformations below."
    )

    # 1. Quality Score & Health Metrics
    m1, m2, m3, m4, m5 = st.columns(5)
    score_delta = round(q_score - 100.0, 1) if q_score < 100 else 0.0
    m1.metric("Data Quality Score", f"{q_score}/100", delta=f"{score_delta}" if score_delta != 0 else "Optimal")
    m2.metric("Missing Values", f"{quality['missing_summary'].get('total_missing_cells', 0):,}", help=f"{quality['missing_summary'].get('overall_missing_pct', 0.0)}% of all cells")
    m3.metric("Duplicate Rows", f"{quality['duplicate_summary'].get('duplicate_rows_count', 0):,}", help=f"{quality['duplicate_summary'].get('duplicate_rows_pct', 0.0)}% of records")
    m4.metric("Constant Columns", f"{len(quality.get('constant_columns', []))}")
    total_outliers = sum(v["count"] for v in quality.get("outlier_summary", {}).values())
    m5.metric("Outlier Points", f"{total_outliers:,}")

    # Quality status bar
    color_score = "#10B981" if q_score >= 80 else ("#F59E0B" if q_score >= 60 else "#EF4444")
    st.markdown(
        f"""
        <div style="background: rgba(148, 163, 184, 0.15); border-radius: 9999px; height: 10px; width: 100%; margin: 12px 0 20px 0; overflow: hidden;">
            <div style="background: {color_score}; height: 100%; width: {q_score}%; border-radius: 9999px;"></div>
        </div>
        """,
        unsafe_allow_html=True
    )

    tab_issues, tab_cleaner, tab_history = st.tabs(["⚠️ Detected Health Issues", "🧹 Interactive Cleaning Studio", "📜 Cleaning Audit History"])

    # ---------------- TAB 1: DETECTED ISSUES ----------------
    with tab_issues:
        issues = quality.get("issues", [])
        if not issues:
            st.success("🌟 Exemplary data hygiene! No critical quality flaws detected in the active dataset.")
        else:
            for iss in issues:
                sev = iss.get("severity", "medium")
                sev_color = "#EF4444" if sev == "high" else ("#F59E0B" if sev == "medium" else "#3B82F6")
                st.markdown(
                    f"""
                    <div style="border-left: 4px solid {sev_color}; background: {'#1E293B' if is_dark else '#F8FAFC'}; padding: 12px 16px; border-radius: 6px; margin-bottom: 8px;">
                        <span style="font-weight: 700; color: {'#F8FAFC' if is_dark else '#0F172A'};">{iss.get('title')}</span>
                        <div style="font-size: 0.85rem; color: {'#94A3B8' if is_dark else '#64748B'}; margin-top: 4px;">{iss.get('details')}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        # Detailed Breakdowns
        col_miss, col_out = st.columns(2)
        with col_miss:
            st.markdown("##### Missing Values by Column")
            miss_cols = quality.get("missing_summary", {}).get("columns", [])
            if miss_cols:
                st.dataframe(pd.DataFrame(miss_cols), width="stretch")
            else:
                st.caption("No columns contain missing values.")

        with col_out:
            st.markdown("##### Numeric Outlier Summary (1.5x IQR)")
            outliers = quality.get("outlier_summary", {})
            if outliers:
                out_rows = [{"Column": k, "Outlier Count": v["count"], "Outlier %": f"{v['percentage']}%", "Bounds": f"[{v['lower_bound']} - {v['upper_bound']}]"} for k, v in outliers.items()]
                st.dataframe(pd.DataFrame(out_rows), width="stretch")
            else:
                st.caption("No severe numeric outliers detected.")

    # ---------------- TAB 2: INTERACTIVE CLEANING STUDIO ----------------
    with tab_cleaner:
        st.markdown("##### Safe Transformation Pipeline (Non-Destructive)")
        st.write("Test transformations with live preview before applying to the active dataset session.")

        action = st.selectbox(
            "Select Cleaning Operation",
            options=[
                "Remove Duplicate Rows",
                "Drop Constant Columns",
                "Fill Missing Values (Imputation)",
                "Handle Numeric Outliers (Cap / Remove)",
                "Standardize Text / Categories",
                "Convert Column Data Type"
            ],
            key="cleaner_select_action"
        )

        params = {}
        if action == "Remove Duplicate Rows":
            st.caption(f"Removes exact duplicate rows across all columns. Current duplicates: {quality['duplicate_summary'].get('duplicate_rows_count', 0)}")

        elif action == "Drop Constant Columns":
            const_cols = quality.get("constant_columns", [])
            st.caption(f"Drops columns with single unique value. Detected: {', '.join(const_cols) if const_cols else 'None'}")

        elif action == "Fill Missing Values (Imputation)":
            c_fill1, c_fill2 = st.columns(2)
            cols_with_miss = [c["column"] for c in quality.get("missing_summary", {}).get("columns", [])]
            with c_fill1:
                target_col = st.selectbox("Column to Impute", options=cols_with_miss if cols_with_miss else list(active_df.columns), key="fill_col_sel")
            with c_fill2:
                is_num = pd.api.types.is_numeric_dtype(active_df[target_col])
                strat_options = ["median", "mean", "mode", "forward_fill", "drop_rows", "constant"] if is_num else ["mode", "forward_fill", "drop_rows", "constant"]
                strategy = st.selectbox("Imputation Strategy", options=strat_options, key="fill_strat_sel")
            params = {"column": target_col, "strategy": strategy}

        elif action == "Handle Numeric Outliers (Cap / Remove)":
            num_cols = active_df.select_dtypes(include=["number"]).columns.tolist()
            c_out1, c_out2 = st.columns(2)
            with c_out1:
                target_col = st.selectbox("Numeric Column", options=num_cols if num_cols else ["None"], key="outlier_col_sel")
            with c_out2:
                out_opt = st.selectbox("Outlier Handling Method", options=["cap", "remove"], key="outlier_method_sel")
            params = {"column": target_col, "action": out_opt}

        elif action == "Standardize Text / Categories":
            cat_cols = active_df.select_dtypes(include=["object", "string", "category"]).columns.tolist()
            c_std1, c_std2 = st.columns(2)
            with c_std1:
                target_col = st.selectbox("Text / Categorical Column", options=cat_cols if cat_cols else ["None"], key="std_col_sel")
            with c_std2:
                case_opt = st.selectbox("Casing & Formatting", options=["title", "lower", "upper", "trim_only"], key="std_case_sel")
            params = {"column": target_col, "case": case_opt}

        elif action == "Convert Column Data Type":
            c_conv1, c_conv2 = st.columns(2)
            with c_conv1:
                target_col = st.selectbox("Target Column", options=list(active_df.columns), key="conv_col_sel")
            with c_conv2:
                target_type = st.selectbox("New Data Type", options=["numeric", "datetime", "string", "category"], key="conv_type_sel")
            params = {"column": target_col, "target_type": target_type}

        # Action mapping key
        action_key_map = {
            "Remove Duplicate Rows": "remove_duplicates",
            "Drop Constant Columns": "drop_constants",
            "Fill Missing Values (Imputation)": "fill_missing",
            "Handle Numeric Outliers (Cap / Remove)": "handle_outliers",
            "Standardize Text / Categories": "standardize_categories",
            "Convert Column Data Type": "convert_type"
        }
        act_key = action_key_map[action]

        c_prev, c_apply = st.columns([1, 1])
        with c_prev:
            if st.button("👁️ Preview Transformation", key="preview_clean_btn", width="stretch"):
                preview_df, impact = QualityAgent.preview_clean_action(active_df, act_key, params)
                st.session_state["cleaning_preview"] = {
                    "df": preview_df,
                    "impact": impact,
                    "action_key": act_key,
                    "params": params
                }

        with c_apply:
            if st.button("✅ Apply Transformation to Dataset", type="primary", key="apply_clean_btn", width="stretch"):
                cleaned_df, impact = QualityAgent.preview_clean_action(active_df, act_key, params)

                # Record in history
                history = st.session_state.get("cleaning_history", [])
                history.append({
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                    "action": action,
                    "details": impact["details"],
                    "previous_df": active_df.copy()
                })
                st.session_state["cleaning_history"] = history
                st.session_state["active_df"] = cleaned_df
                if "cleaning_preview" in st.session_state:
                    del st.session_state["cleaning_preview"]

                # Invalidate pipeline results to recalculate
                if "pipeline_results" in st.session_state:
                    del st.session_state["pipeline_results"]

                st.success(f"Applied: {impact['details']}")
                st.rerun()

        # Render preview box if requested
        if "cleaning_preview" in st.session_state:
            prev = st.session_state["cleaning_preview"]
            imp = prev["impact"]
            st.markdown(
                f"""
                <div style="background: rgba(59, 130, 246, 0.1); border: 1px solid #3B82F6; border-radius: 8px; padding: 12px; margin: 15px 0;">
                    <b>Transformation Preview:</b> {imp['details']}<br/>
                    <small>Rows: {imp['initial_rows']:,} → {imp['final_rows']:,} ({imp['row_delta']:+} rows) | Total Missing: {imp['initial_missing']:,} → {imp['final_missing']:,}</small>
                </div>
                """,
                unsafe_allow_html=True
            )
            with st.expander("Preview Sample Rows After Transformation", expanded=True):
                st.dataframe(prev["df"].head(10), width="stretch")

    # ---------------- TAB 3: AUDIT HISTORY & ROLLBACK ----------------
    with tab_history:
        st.markdown("##### Transformation Audit Trail")
        history = st.session_state.get("cleaning_history", [])

        if not history:
            st.caption("No transformations applied yet in this session. Original raw data is intact.")
        else:
            hist_table = [{"Step": idx + 1, "Time": h["timestamp"], "Operation": h["action"], "Impact": h["details"]} for idx, h in enumerate(history)]
            st.dataframe(pd.DataFrame(hist_table), width="stretch")

            c_undo, c_revert = st.columns(2)
            with c_undo:
                if st.button("↩️ Undo Last Transformation", key="undo_last_clean_btn", width="stretch"):
                    last_step = history.pop()
                    st.session_state["active_df"] = last_step["previous_df"]
                    st.session_state["cleaning_history"] = history
                    if "pipeline_results" in st.session_state:
                        del st.session_state["pipeline_results"]
                    st.success(f"Undid transformation: {last_step['action']}")
                    st.rerun()

            with c_revert:
                if st.button("🔄 Revert All to Raw Dataset", key="revert_all_raw_btn", width="stretch"):
                    st.session_state["active_df"] = raw_df.copy()
                    st.session_state["cleaning_history"] = []
                    if "pipeline_results" in st.session_state:
                        del st.session_state["pipeline_results"]
                    st.success("Reverted completely to original uploaded dataset.")
                    st.rerun()
