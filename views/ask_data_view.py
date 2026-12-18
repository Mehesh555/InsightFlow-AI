"""
AI Data Chatbot View (🤖 AI Data Chat).
Conversational natural language data query interface grounded in deterministic pandas execution,
supporting OpenAI/Gemini/Anthropic when keys are provided, and 100% offline mathematical calculations.
Features interactive Plotly charts, supporting data tables, one-click pinning to Custom Dashboard,
and responsive conversational history.
"""
from typing import Dict, Any, List, Optional
import html
import streamlit as st
import pandas as pd

from agents.orchestrator import AgentOrchestrator
from services.llm_service import LLMService
from utils.formatting import clean_column_name, format_number


def render_ask_data_view(orchestrator: AgentOrchestrator, is_dark: bool = True):
    """Render conversational '🤖 AI Data Chat' analytical module."""
    if "active_df" not in st.session_state or "metadata" not in st.session_state:
        st.info("No active dataset loaded. Please upload a dataset or select a curated sample from the Overview page.")
        if st.button("Go to Overview / Upload", key="chat_goto_upload", width="stretch"):
            st.session_state["active_nav"] = "📋 Overview"
            st.rerun()
        return

    active_df = st.session_state["active_df"]
    metadata = st.session_state["metadata"]
    profile = st.session_state.get("pipeline_results", {}).get("profile", {})
    if not profile:
        meta = st.session_state["metadata"]
        res = orchestrator.run_pipeline(active_df, meta, is_dark=is_dark)
        st.session_state["pipeline_results"] = res
        profile = res["profile"]

    q_agent = orchestrator.get_question_agent(active_df, profile, is_dark=is_dark)
    llm_service = LLMService()

    # Initialize chat messages in session state
    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = []

    # -------------------------------------------------------------------------
    # 1. Header & Engine Telemetry
    # -------------------------------------------------------------------------
    header_col1, header_col2 = st.columns([3.5, 1.5])
    with header_col1:
        st.markdown(
            """
            <div style="margin-bottom: 4px;">
                <h1 style="font-size: 1.85rem; font-weight: 800; color: #F8FAFC; margin: 0; letter-spacing: -0.02em;">
                    🤖 AI Data Chatbot
                </h1>
                <p style="color: #94A3B8; font-size: 0.92rem; margin: 4px 0 12px 0;">
                    Conversational natural language analytics powered by grounded deterministic computation.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with header_col2:
        if st.button("🗑️ Clear Conversation", width="stretch", key="chat_clear_btn", help="Reset chat history for current dataset"):
            st.session_state["chat_messages"] = []
            st.toast("🧹 Chat history cleared.", icon="🗑️")
            st.rerun()

    # Active Dataset & Engine Status Banner
    filename = metadata.get("filename", "Dataset")
    row_count = metadata.get("row_count", len(active_df))
    col_count = metadata.get("col_count", len(active_df.columns))

    if llm_service.is_configured:
        engine_label = f"🟢 Hybrid Engine ({llm_service.active_provider} + Deterministic Pandas)"
        engine_border = "#10B981"
        engine_bg = "rgba(16, 185, 129, 0.12)"
        engine_color = "#34D399"
    else:
        engine_label = "⚡ Deterministic Calculation Engine (Zero Hallucination • 100% Grounded Local Pandas)"
        engine_border = "#3B82F6"
        engine_bg = "rgba(59, 130, 246, 0.12)"
        engine_color = "#60A5FA"

    st.markdown(
        f"""
        <div style="background: #111A2D; border: 1px solid #202B42; border-radius: 10px; padding: 10px 16px; margin-bottom: 16px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
            <div style="display: flex; align-items: center; gap: 10px;">
                <span style="font-size: 0.82rem; font-weight: 700; color: #94A3B8; text-transform: uppercase;">Active Dataset:</span>
                <span style="font-size: 0.88rem; font-weight: 700; color: #F8FAFC;">{filename}</span>
                <span style="background: rgba(99, 102, 241, 0.15); color: #818CF8; border: 1px solid rgba(99, 102, 241, 0.3); font-size: 0.72rem; font-weight: 600; padding: 2px 7px; border-radius: 4px;">
                    {row_count:,} rows × {col_count} cols
                </span>
            </div>
            <div style="background: {engine_bg}; border: 1px solid {engine_border}55; color: {engine_color}; font-size: 0.75rem; font-weight: 600; padding: 4px 10px; border-radius: 6px;">
                {engine_label}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # -------------------------------------------------------------------------
    # 2. Dynamic Suggested Query Chips
    # -------------------------------------------------------------------------
    num_cols = profile.get("numeric_columns", [])
    cat_cols = profile.get("categorical_columns", [])
    date_cols = profile.get("datetime_columns", [])

    suggested_queries = []
    if num_cols and cat_cols:
        suggested_queries.append(f"Top 5 {clean_column_name(cat_cols[0])} by {clean_column_name(num_cols[0])}")
        suggested_queries.append(f"Average {clean_column_name(num_cols[0])} per {clean_column_name(cat_cols[0])}")
    if num_cols:
        suggested_queries.append(f"What is the total {clean_column_name(num_cols[0])}?")
    if cat_cols:
        suggested_queries.append(f"How many unique {clean_column_name(cat_cols[0])} are there?")
    if date_cols and num_cols:
        suggested_queries.append(f"Show trend of {clean_column_name(num_cols[0])} over time")
    if len(num_cols) >= 2:
        suggested_queries.append(f"Correlation between {clean_column_name(num_cols[0])} and {clean_column_name(num_cols[1])}")
    if num_cols:
        suggested_queries.append(f"Detect outliers in {clean_column_name(num_cols[0])}")
    suggested_queries.append("Are there any missing values in this dataset?")

    # Display suggestion chips
    with st.expander("💡 Suggested Questions (Click any chip to ask)", expanded=(len(st.session_state["chat_messages"]) == 0)):
        chip_cols = st.columns(min(3, len(suggested_queries)))
        for i, query_text in enumerate(suggested_queries[:6]):
            with chip_cols[i % len(chip_cols)]:
                if st.button(f"🔍 {query_text}", key=f"chat_chip_{i}", width="stretch"):
                    st.session_state["pending_chat_query"] = query_text
                    st.rerun()

    # -------------------------------------------------------------------------
    # 3. Conversational Message Bubbles
    # -------------------------------------------------------------------------
    chat_container = st.container()

    with chat_container:
        if not st.session_state["chat_messages"]:
            st.markdown(
                """
                <div style="text-align: center; padding: 40px 20px; background: #111A2D; border: 1px dashed #202B42; border-radius: 12px; margin: 15px 0;">
                    <div style="font-size: 2.2rem; margin-bottom: 8px;">🤖</div>
                    <h3 style="color: #F8FAFC; margin-bottom: 6px; font-weight: 700;">InsightFlow AI Assistant Ready</h3>
                    <p style="color: #94A3B8; font-size: 0.88rem; max-width: 550px; margin: 0 auto;">
                        Ask any analytical question in plain English. Queries are computed directly against the active dataframe using safe mathematical operations.
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )
        else:
            for idx, msg in enumerate(st.session_state["chat_messages"]):
                role = msg.get("role", "assistant")
                with st.chat_message(role, avatar="🧑‍💻" if role == "user" else "🤖"):
                    if role == "user":
                        st.markdown(f"**{msg.get('content', '')}**")
                    else:
                        intent = msg.get("intent", "ANALYSIS")
                        cols_used = msg.get("columns_used", [])
                        col_tags = ", ".join([clean_column_name(c) for c in cols_used]) if cols_used else "Full Dataset"

                        # Status pill strip
                        st.markdown(
                            f"""
                            <div style="display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 10px;">
                                <span style="background: rgba(16, 185, 129, 0.15); color: #34D399; border: 1px solid rgba(16, 185, 129, 0.3); font-size: 0.72rem; font-weight: 600; padding: 2px 7px; border-radius: 4px;">
                                    Intent: {intent}
                                </span>
                                <span style="background: rgba(99, 102, 241, 0.15); color: #818CF8; border: 1px solid rgba(99, 102, 241, 0.3); font-size: 0.72rem; font-weight: 600; padding: 2px 7px; border-radius: 4px;">
                                    Target Dimensions: {col_tags}
                                </span>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )

                        # Answer Narrative
                        st.markdown(msg.get("content", ""))

                        # Visual Figure
                        fig = msg.get("figure")
                        if fig is not None:
                            st.plotly_chart(fig, width="stretch", key=f"chat_figure_{idx}")

                            # Action buttons for figure: Pin to Dashboard & Download HTML
                            act_col1, act_col2 = st.columns([1, 1])
                            with act_col1:
                                payload = msg.get("chart_payload")
                                if payload:
                                    if st.button("📌 Pin Chart to Custom Dashboard", key=f"pin_chat_fig_{idx}", width="stretch", type="secondary"):
                                        if "custom_visualizations" not in st.session_state:
                                            st.session_state["custom_visualizations"] = []

                                        st.session_state["custom_visualizations"].append({
                                            "id": f"chat_pin_{int(pd.Timestamp.now().timestamp())}_{idx}",
                                            "title": payload.get("title", f"Visual: {intent}"),
                                            "type": f"{payload.get('chart_type', 'Bar')} Chart",
                                            "rationale": f"Generated via AI Data Chat for query: '{msg.get('user_query', '')}'.",
                                            "columns": [payload.get("x_col", "")] + ([payload.get("y_col")] if payload.get("y_col") else []),
                                            "config": {
                                                "title": payload.get("title", "Chatbot Visualization"),
                                                "chart_type": payload.get("chart_type", "Bar"),
                                                "x_col": payload.get("x_col", active_df.columns[0]),
                                                "y_col": payload.get("y_col", "Count of Records"),
                                                "agg_func": payload.get("agg_func", "Sum"),
                                                "color_col": "None",
                                                "sort_order": "Descending",
                                                "top_n": payload.get("top_n", 10)
                                            }
                                        })
                                        st.toast("✅ Visualization successfully pinned to Custom Dashboard!", icon="📌")
                                        st.rerun()

                            with act_col2:
                                html_data = fig.to_html(include_plotlyjs="cdn")
                                st.download_button(
                                    "📥 Download Chart (HTML)",
                                    data=html_data,
                                    file_name=f"chat_visual_{idx}.html",
                                    mime="text/html",
                                    key=f"dl_chat_fig_{idx}",
                                    width="stretch"
                                )

                        # Supporting Data Table
                        table = msg.get("data_table")
                        if table is not None and not table.empty:
                            with st.expander("📊 Supporting Data Table", expanded=False):
                                st.dataframe(table, width="stretch")

                        # Mathematical Evidence
                        evidence = msg.get("evidence")
                        if evidence:
                            st.markdown(
                                f"""
                                <div style="font-family: monospace; font-size: 0.74rem; color: #94A3B8; background: #0B1020; border: 1px solid #202B42; padding: 6px 10px; border-radius: 6px; margin-top: 8px;">
                                    📐 <b>Calculation Trace:</b> {html.escape(evidence)}
                                </div>
                                """,
                                unsafe_allow_html=True
                            )

    # -------------------------------------------------------------------------
    # 4. Chat Input & Processing
    # -------------------------------------------------------------------------
    # Handle pending query from suggestion chips
    pending_query = st.session_state.pop("pending_chat_query", None)
    typed_query = st.chat_input("Ask a question about your data (e.g. Total revenue by region, top 5 models, trend over time)...")

    query_to_process = pending_query or typed_query

    if query_to_process:
        # Record user message
        st.session_state["chat_messages"].append({
            "role": "user",
            "content": query_to_process
        })

        with st.spinner("🤖 Analyzing query intent & executing grounded pandas calculations..."):
            result = q_agent.answer_question(query_to_process)

            # Record assistant response
            st.session_state["chat_messages"].append({
                "role": "assistant",
                "content": result.get("answer_text", ""),
                "intent": result.get("intent", "ANALYSIS"),
                "evidence": result.get("evidence", ""),
                "figure": result.get("figure"),
                "data_table": result.get("data_table"),
                "columns_used": result.get("columns_used", []),
                "chart_payload": result.get("chart_payload"),
                "user_query": query_to_process
            })

        st.rerun()
