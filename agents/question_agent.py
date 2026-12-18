"""
Autonomous AI Data Analyst Chatbot Agent.
Parses natural language analytical inquiries into deterministic, grounded Pandas operations,
guaranteeing zero mathematical hallucination across any dataset domain (Sales, Healthcare, HR, Finance, etc.).
Features dynamic schema inspection, synonym-aware column resolution, multi-metric aggregations,
time-series trendlines, statistical correlation, and interactive Plotly figures with 1-click dashboard pinning.
"""
from typing import Dict, List, Any, Optional, Tuple, Union
import re
import difflib
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from core.analysis_tools import AnalysisTools
from core.chart_builder import ChartBuilder
from services.llm_service import LLMService
from utils.formatting import clean_column_name, format_number, format_delta
from utils.logging_config import get_logger

logger = get_logger("question_agent")


class QuestionAgent:
    """Grounded Natural Language Analytical Query Agent."""

    # Common business concept synonyms mapped to canonical concepts
    SYNONYM_MAP = {
        "revenue": ["revenue", "sales", "turnover", "income", "amount", "total_sales", "price_lakh", "gross_sales"],
        "profit": ["profit", "net_profit", "margin", "net_income", "earnings", "operating_profit"],
        "sales": ["sales", "revenue", "turnover", "orders", "units_sold"],
        "quantity": ["quantity", "units", "units_sold", "volume", "qty", "count"],
        "price": ["price", "cost", "unit_price", "rate", "fare", "amount", "price_lakh"],
        "cost": ["cost", "expense", "expenses", "spend", "expenditure"],
        "salary": ["salary", "wage", "compensation", "pay", "annual_salary"],
        "rating": ["rating", "ratings", "score", "satisfaction", "review_score", "stars"],
        "date": ["date", "order_date", "sale_date", "hire_date", "timestamp", "period", "time", "year", "month"],
        "region": ["region", "territory", "location", "area", "zone", "state", "city", "country"],
        "product": ["product", "item", "sku", "model", "brand", "category", "car_make", "vehicle_type"],
        "category": ["category", "segment", "type", "department", "genre", "classification"],
        "department": ["department", "dept", "division", "team", "unit"],
        "employee": ["employee", "staff", "worker", "personnel", "emp_id"],
        "customer": ["customer", "client", "buyer", "user", "patient", "student"],
        "marks": ["marks", "grade", "score", "points", "percentage"],
        "attendance": ["attendance", "present", "attendance_rate", "presence"],
        "age": ["age", "years"],
        "mileage": ["mileage", "distance", "odometer"]
    }

    def __init__(self, df: pd.DataFrame, profile: Dict[str, Any], is_dark: bool = True):
        self.df = df
        self.profile = profile
        self.is_dark = is_dark
        self.numeric_cols = profile.get("numeric_columns", [])
        self.categorical_cols = profile.get("categorical_columns", [])
        self.datetime_cols = profile.get("datetime_columns", [])
        self.llm_service = LLMService()

    def answer_question(self, question: str) -> Dict[str, Any]:
        """
        Process user question safely, execute analytical calculations, and generate response.
        Returns: {
            "intent": str,
            "answer_text": str,
            "evidence": str,
            "figure": Optional[go.Figure],
            "data_table": Optional[pd.DataFrame],
            "columns_used": List[str],
            "chart_payload": Optional[Dict[str, Any]]
        }
        """
        if not question or not question.strip():
            return {
                "intent": "EMPTY",
                "answer_text": "Please enter a specific question about your dataset.",
                "evidence": "No query provided.",
                "figure": None,
                "data_table": None,
                "columns_used": [],
                "chart_payload": None
            }

        q = question.strip().lower()

        # ---------------------------------------------------------------------
        # 1. Dataset Metadata Queries (Rows, Columns, Nulls, Duplicates, Schema)
        # ---------------------------------------------------------------------
        meta_res = self._check_metadata_queries(q)
        if meta_res:
            return self._finalize_response(question, meta_res)

        # ---------------------------------------------------------------------
        # 2. Extract Requested Columns and Validate Mentions
        # ---------------------------------------------------------------------
        matched_cols, requested_concepts = self._resolve_columns_and_concepts(q)

        # Anti-hallucination check: if user asked for a specific metric that doesn't exist
        for concept, syns in self.SYNONYM_MAP.items():
            if any(re.search(rf"\b{re.escape(s)}\b", q) for s in syns[:2]):
                # User explicitly asked about this concept
                matched_for_concept = [c for c in matched_cols if any(s in str(c).lower() for s in syns)]
                if not matched_for_concept and concept in ["revenue", "profit", "salary", "marks", "price", "cost", "attendance"]:
                    # Requested concept strictly absent from dataset
                    return {
                        "intent": "UNAVAILABLE_METRIC",
                        "answer_text": (
                            f"The dataset does not contain a **{concept.capitalize()}** column. "
                            f"Available numeric columns are: **{', '.join([clean_column_name(c) for c in self.numeric_cols]) or 'None'}**.\n\n"
                            f"Please ask a question referring to one of the available dataset columns."
                        ),
                        "evidence": f"Requested metric '{concept}' not found in DataFrame schema: {list(self.df.columns)}",
                        "figure": None,
                        "data_table": None,
                        "columns_used": [],
                        "chart_payload": None
                    }

        # ---------------------------------------------------------------------
        # 3. Route to Intent-Specific Calculators
        # ---------------------------------------------------------------------
        # Check Trend
        if any(w in q for w in ["trend", "over time", "timeline", "monthly", "yearly", "growth", "trajectory"]):
            res = self._handle_trend(q, matched_cols)
        # Check Correlation
        elif any(w in q for w in ["correlation", "relationship", "relate", "vs", "versus"]):
            res = self._handle_correlation(q, matched_cols)
        # Check Outliers / Anomalies
        elif any(w in q for w in ["outlier", "outliers", "anomaly", "anomalies", "unusual", "extreme"]):
            res = self._handle_outliers(q, matched_cols)
        # Check Missing Data
        elif any(w in q for w in ["missing", "null", "empty", "na", "incomplete", "blank"]):
            res = self._handle_missing(q, matched_cols)
        # Check Ranking / Extremes (Highest, Lowest, Top N, Best, Worst)
        elif any(w in q for w in ["highest", "lowest", "top", "best", "worst", "maximum", "max", "minimum", "min", "leader", "trailing"]):
            res = self._handle_extremes(q, matched_cols)
        # Check Grouped Aggregations / Breakdown (by, per, for each, compare)
        elif any(w in q for w in ["by", "per", "grouped by", "breakdown", "compare", "comparison", "across", "for each"]):
            res = self._handle_grouped_aggregation(q, matched_cols)
        # Check Single Metric Aggregation (Total, Average, Count, Median, StdDev)
        elif any(w in q for w in ["total", "sum", "average", "avg", "mean", "median", "distinct", "unique", "count", "standard deviation", "std"]):
            res = self._handle_single_aggregation(q, matched_cols)
        else:
            # General overview / descriptive summary
            res = self._handle_summary(q, matched_cols)

        return self._finalize_response(question, res)

    def _finalize_response(self, user_query: str, res: Dict[str, Any]) -> Dict[str, Any]:
        """Optionally enhance ground truth calculations with LLM narrative."""
        if self.llm_service.is_configured and res.get("answer_text"):
            try:
                enhanced = self.llm_service.enhance_explanation(
                    user_query=user_query,
                    ground_truth_answer=res["answer_text"],
                    evidence=res.get("evidence", "")
                )
                if enhanced and len(enhanced.strip()) > 10:
                    res["answer_text"] = enhanced
            except Exception as e:
                logger.warning(f"LLM explanation enhancement skipped: {e}")
        return res

    def _check_metadata_queries(self, q: str) -> Optional[Dict[str, Any]]:
        """Handle metadata questions like total rows, total columns, missing values, duplicates."""
        # Columns Count / List
        if any(p in q for p in ["how many columns", "number of columns", "total columns", "column count", "count of columns", "what are the columns", "list columns"]):
            col_list = list(self.df.columns)
            clean_cols = [f"`{c}`" for c in col_list]
            return {
                "intent": "METADATA_COLUMNS",
                "answer_text": (
                    f"The dataset contains **{len(col_list)} columns**:\n\n"
                    f"{', '.join(clean_cols)}"
                ),
                "evidence": f"DataFrame.shape[1] = {len(col_list)} columns",
                "figure": None,
                "data_table": pd.DataFrame({"Column Name": col_list, "Data Type": [str(self.df[c].dtype) for c in col_list]}),
                "columns_used": col_list,
                "chart_payload": None
            }

        # Rows / Records Count
        if any(p in q for p in ["how many rows", "number of rows", "total rows", "row count", "how many records", "number of records", "total records", "record count", "how many observations", "dataset size", "sample size"]):
            row_count = len(self.df)
            col_count = len(self.df.columns)
            return {
                "intent": "METADATA_ROWS",
                "answer_text": (
                    f"The dataset contains a total of **{row_count:,} rows (records)** across **{col_count} columns**."
                ),
                "evidence": f"DataFrame.shape[0] = {row_count:,} rows",
                "figure": None,
                "data_table": None,
                "columns_used": [],
                "chart_payload": None
            }

        # Duplicate Rows Count
        if any(p in q for p in ["how many duplicate", "number of duplicates", "duplicate rows", "duplicate records", "are there duplicates"]):
            dup_count = int(self.df.duplicated().sum())
            dup_pct = (dup_count / len(self.df) * 100) if len(self.df) > 0 else 0.0
            return {
                "intent": "METADATA_DUPLICATES",
                "answer_text": (
                    f"Detected **{dup_count:,} duplicate rows** ({dup_pct:.2f}% of data) across all columns."
                    if dup_count > 0 else
                    "Great news! The dataset contains **0 duplicate rows**."
                ),
                "evidence": f"DataFrame.duplicated().sum() = {dup_count:,}",
                "figure": None,
                "data_table": None,
                "columns_used": [],
                "chart_payload": None
            }

        return None

    def _resolve_columns_and_concepts(self, q: str) -> Tuple[List[str], List[str]]:
        """Intelligently match query terms against DataFrame columns using exact, clean, and synonym checks."""
        matched_cols: List[str] = []
        matched_concepts: List[str] = []
        all_cols = list(self.df.columns)

        # 1. Exact string and clean match
        for col in all_cols:
            col_str = str(col).lower()
            col_clean = re.sub(r'[\s_]+', ' ', col_str)
            if col_str in q or col_clean in q:
                if col not in matched_cols:
                    matched_cols.append(col)

        # 2. Synonym matching
        for concept, synonyms in self.SYNONYM_MAP.items():
            if any(re.search(rf"\b{re.escape(s)}\b", q) for s in synonyms):
                matched_concepts.append(concept)
                # Find matching column in df
                for col in all_cols:
                    col_l = str(col).lower()
                    if any(s in col_l for s in synonyms):
                        if col not in matched_cols:
                            matched_cols.append(col)

        # 3. Fuzzy match fallback for individual words
        if not matched_cols:
            words = re.findall(r'\b[a-zA-Z0-9_]{3,}\b', q)
            for w in words:
                matches = difflib.get_close_matches(w, [str(c).lower() for c in all_cols], n=1, cutoff=0.82)
                if matches:
                    actual = [c for c in all_cols if str(c).lower() == matches[0]][0]
                    if actual not in matched_cols:
                        matched_cols.append(actual)

        return matched_cols, matched_concepts

    def _extract_limit(self, q: str, default: int = 5) -> int:
        """Extract requested top N count like 'top 5' or '10 products'."""
        m = re.search(r'\b(?:top|bottom|first|last|leading)\s+(\d+)\b', q)
        if m:
            return max(1, min(int(m.group(1)), 50))
        m2 = re.search(r'\b(\d+)\s+(?:products|categories|items|models|brands|rows|records)\b', q)
        if m2:
            return max(1, min(int(m2.group(1)), 50))
        return default

    def _handle_single_aggregation(self, q: str, matched_cols: List[str]) -> Dict[str, Any]:
        """Compute single-column aggregations: sum, average, median, count, std, min, max, nunique."""
        num_candidates = [c for c in matched_cols if c in self.numeric_cols]
        cat_candidates = [c for c in matched_cols if c in self.categorical_cols]

        # Distinct Count / Unique Values
        if any(w in q for w in ["distinct", "unique"]):
            target_col = cat_candidates[0] if cat_candidates else (num_candidates[0] if num_candidates else (matched_cols[0] if matched_cols else self.df.columns[0]))
            count_val = int(self.df[target_col].nunique())
            return {
                "intent": "AGGREGATION",
                "answer_text": f"There are **{count_val:,} unique (distinct)** values in **{clean_column_name(target_col)}**.",
                "evidence": f"COUNT(DISTINCT {target_col}) = {count_val:,}",
                "figure": None,
                "data_table": None,
                "columns_used": [target_col],
                "chart_payload": None
            }

        # If no numeric column was referenced or matched
        if not num_candidates:
            if cat_candidates:
                target_col = cat_candidates[0]
                total_cnt = int(self.df[target_col].count())
                return {
                    "intent": "AGGREGATION",
                    "answer_text": f"There are **{total_cnt:,} total entries** recorded for **{clean_column_name(target_col)}**.",
                    "evidence": f"COUNT({target_col}) = {total_cnt:,}",
                    "figure": None,
                    "data_table": None,
                    "columns_used": [target_col],
                    "chart_payload": None
                }
            return self._handle_summary(q, matched_cols)

        metric_col = num_candidates[0]
        s = self.df[metric_col].dropna()

        if any(w in q for w in ["average", "avg", "mean"]):
            val = float(s.mean())
            agg_name = "Average (Mean)"
            formula = f"AVG({metric_col})"
        elif any(w in q for w in ["median"]):
            val = float(s.median())
            agg_name = "Median"
            formula = f"MEDIAN({metric_col})"
        elif any(w in q for w in ["std", "standard deviation", "variance"]):
            val = float(s.std())
            agg_name = "Standard Deviation"
            formula = f"STDDEV({metric_col})"
        elif any(w in q for w in ["min", "minimum", "lowest"]):
            val = float(s.min())
            agg_name = "Minimum"
            formula = f"MIN({metric_col})"
        elif any(w in q for w in ["max", "maximum", "highest"]):
            val = float(s.max())
            agg_name = "Maximum"
            formula = f"MAX({metric_col})"
        elif any(w in q for w in ["count"]):
            val = float(s.count())
            agg_name = "Count"
            formula = f"COUNT({metric_col})"
        else:
            val = float(s.sum())
            agg_name = "Total Cumulative Sum"
            formula = f"SUM({metric_col})"

        return {
            "intent": "AGGREGATION",
            "answer_text": f"The **{agg_name}** of **{clean_column_name(metric_col)}** is **{format_number(val)}**.",
            "evidence": f"{formula} = {val:,.2f} calculated across {len(s):,} valid records",
            "figure": None,
            "data_table": None,
            "columns_used": [metric_col],
            "chart_payload": None
        }

    def _handle_grouped_aggregation(self, q: str, matched_cols: List[str]) -> Dict[str, Any]:
        """Compute metric grouped by categorical dimension with top N ranking and visual bar chart."""
        cat_candidates = [c for c in matched_cols if c in self.categorical_cols] or self.categorical_cols
        num_candidates = [c for c in matched_cols if c in self.numeric_cols]
        top_n = self._extract_limit(q, default=10)

        if not cat_candidates:
            return self._handle_single_aggregation(q, matched_cols)

        dim_col = cat_candidates[0]

        # Determine aggregation method
        if any(w in q for w in ["average", "avg", "mean"]):
            agg_func = "mean"
            agg_label = "Average"
        elif any(w in q for w in ["median"]):
            agg_func = "median"
            agg_label = "Median"
        elif any(w in q for w in ["distinct", "unique"]):
            agg_func = "nunique"
            agg_label = "Distinct Count"
        elif any(w in q for w in ["min", "minimum"]):
            agg_func = "min"
            agg_label = "Minimum"
        elif any(w in q for w in ["max", "maximum"]):
            agg_func = "max"
            agg_label = "Maximum"
        elif any(w in q for w in ["std", "standard deviation"]):
            agg_func = "std"
            agg_label = "Std Dev"
        else:
            agg_func = "sum" if num_candidates else "count"
            agg_label = "Total Sum" if num_candidates else "Record Count"

        if num_candidates:
            metric_col = num_candidates[0]
            grouped = self.df.groupby(dim_col, observed=True)[metric_col].agg(agg_func).reset_index()
            y_col_name = metric_col
        else:
            grouped = self.df.groupby(dim_col, observed=True).size().reset_index(name="Count")
            y_col_name = "Count"
            agg_label = "Record Count"

        grouped = grouped.sort_values(by=y_col_name, ascending=False).head(top_n)
        top_category = str(grouped.iloc[0][dim_col]) if not grouped.empty else "N/A"
        top_value = float(grouped.iloc[0][y_col_name]) if not grouped.empty else 0.0

        chart_title = f"{agg_label} of {clean_column_name(y_col_name)} by {clean_column_name(dim_col)} (Top {top_n})"
        fig = ChartBuilder.create_bar_chart(
            grouped, x_col=dim_col, y_col=y_col_name, is_dark=self.is_dark,
            title=chart_title
        )

        chart_payload = {
            "title": chart_title,
            "chart_type": "Bar",
            "x_col": dim_col,
            "y_col": y_col_name if y_col_name != "Count" else "Count of Records",
            "agg_func": agg_label,
            "top_n": top_n
        }

        ans = (
            f"Based on the active dataset, grouping **{clean_column_name(y_col_name)}** by **{clean_column_name(dim_col)}** "
            f"evaluates the top {min(len(grouped), top_n)} segments.\n\n"
            f"Leading segment is **{top_category}** with **{format_number(top_value)}** ({agg_label})."
        )
        evidence = f"{agg_label.upper()}({y_col_name}) GROUP BY {dim_col} (Top {top_n})"

        return {
            "intent": "GROUPED_AGGREGATION",
            "answer_text": ans,
            "evidence": evidence,
            "figure": fig,
            "data_table": grouped,
            "columns_used": [dim_col, y_col_name] if y_col_name != "Count" else [dim_col],
            "chart_payload": chart_payload
        }

    def _handle_extremes(self, q: str, matched_cols: List[str]) -> Dict[str, Any]:
        """Handle ranking queries like 'top 5 products by revenue', 'highest profit', 'lowest sales'."""
        is_lowest = any(w in q for w in ["lowest", "bottom", "worst", "minimum", "min", "trailing"])
        top_n = self._extract_limit(q, default=1 if any(w in q for w in ["which", "what is the highest", "what is the lowest"]) else 5)

        cat_candidates = [c for c in matched_cols if c in self.categorical_cols]
        # Only fallback to categorical columns if question explicitly mentions category words or ranking
        if not cat_candidates and any(w in q for w in ["which", "category", "product", "per", "by", "brand", "make", "department", "region", "top"]):
            cat_candidates = self.categorical_cols

        num_candidates = [c for c in matched_cols if c in self.numeric_cols] or self.numeric_cols

        if not num_candidates:
            return {
                "intent": "LOWEST" if is_lowest else "HIGHEST",
                "answer_text": "Unable to calculate ranking because no valid numeric metric column was found in the dataset.",
                "evidence": "Requires at least one numeric measure.",
                "figure": None,
                "data_table": None,
                "columns_used": [],
                "chart_payload": None
            }

        metric_col = num_candidates[0]

        if cat_candidates:
            dim_col = cat_candidates[0]
            use_avg = any(w in q for w in ["average", "avg", "mean"])
            agg_func = "mean" if use_avg else "sum"
            agg_name = "Average" if use_avg else "Total"

            grouped, summary = AnalysisTools.run_groupby_aggregation(
                self.df, group_col=dim_col, metric_col=metric_col, agg_func=agg_func, top_n=top_n
            )

            if is_lowest:
                grouped = grouped.sort_values(by=metric_col, ascending=True).head(top_n)
                lead_cat = summary["bottom_category"]
                lead_val = summary["bottom_value"]
                direction_label = "Lowest"
            else:
                grouped = grouped.sort_values(by=metric_col, ascending=False).head(top_n)
                lead_cat = summary["top_category"]
                lead_val = summary["top_value"]
                direction_label = "Highest"

            chart_title = f"{direction_label} {top_n} {clean_column_name(dim_col)} by {agg_name} {clean_column_name(metric_col)}"
            fig = ChartBuilder.create_bar_chart(
                grouped, x_col=dim_col, y_col=metric_col, is_dark=self.is_dark,
                title=chart_title
            )

            chart_payload = {
                "title": chart_title,
                "chart_type": "Bar",
                "x_col": dim_col,
                "y_col": metric_col,
                "agg_func": agg_name,
                "top_n": top_n
            }

            if top_n == 1:
                ans = f"**{lead_cat}** has the {direction_label.lower()} {agg_name.lower()} **{clean_column_name(metric_col)}** at **{format_number(lead_val)}**."
            else:
                ans = (
                    f"**{lead_cat}** ranks #{1 if not is_lowest else len(grouped)} with the {direction_label.lower()} "
                    f"{agg_name.lower()} **{clean_column_name(metric_col)}** at **{format_number(lead_val)}**.\n\n"
                    f"The {direction_label.lower()} {min(len(grouped), top_n)} items are displayed below."
                )

            evidence = f"{agg_func.upper()}({metric_col}) GROUP BY {dim_col} ({direction_label} {top_n})"

            return {
                "intent": "LOWEST" if is_lowest else "HIGHEST",
                "answer_text": ans,
                "evidence": evidence,
                "figure": fig,
                "data_table": grouped,
                "columns_used": [dim_col, metric_col],
                "chart_payload": chart_payload
            }
        else:
            s = self.df[metric_col].dropna()
            val = float(s.min() if is_lowest else s.max())
            ans = f"The {'minimum' if is_lowest else 'maximum'} value in **{clean_column_name(metric_col)}** is **{format_number(val)}**."
            evidence = f"{'MIN' if is_lowest else 'MAX'}({metric_col}) = {val:,.2f}"
            return {
                "intent": "LOWEST" if is_lowest else "HIGHEST",
                "answer_text": ans,
                "evidence": evidence,
                "figure": None,
                "data_table": None,
                "columns_used": [metric_col],
                "chart_payload": None
            }

    def _handle_trend(self, q: str, matched_cols: List[str]) -> Dict[str, Any]:
        """Compute time series trend over datetime column."""
        date_candidates = [c for c in matched_cols if c in self.datetime_cols] or self.datetime_cols
        num_candidates = [c for c in matched_cols if c in self.numeric_cols] or self.numeric_cols

        if not date_candidates:
            return {
                "intent": "TREND",
                "answer_text": (
                    "Unable to calculate time-series trend because no valid date/time column was detected in this dataset. "
                    f"Available columns are: **{', '.join([clean_column_name(c) for c in self.df.columns])}**."
                ),
                "evidence": "Time series analysis requires a column parsed as datetime.",
                "figure": None,
                "data_table": None,
                "columns_used": [],
                "chart_payload": None
            }

        if not num_candidates:
            return {
                "intent": "TREND",
                "answer_text": "No numeric metric found to plot trend over time.",
                "evidence": "Requires at least one numeric measure.",
                "figure": None,
                "data_table": None,
                "columns_used": [],
                "chart_payload": None
            }

        date_col = date_candidates[0]
        metric_col = num_candidates[0]

        ts_data, summary = AnalysisTools.analyze_time_series(self.df, date_col=date_col, metric_col=metric_col)
        chart_title = f"{clean_column_name(metric_col)} Trend Over Time"

        fig = ChartBuilder.create_line_chart(
            ts_data, date_col=date_col, metric_col=metric_col, is_dark=self.is_dark,
            title=chart_title
        )

        direction = summary.get("direction", "neutral").lower()
        growth = summary.get("overall_growth_pct", 0.0)
        ans = (
            f"The trend for **{clean_column_name(metric_col)}** over time is **{direction}** "
            f"with a net change of **{format_delta(growth / 100.0)}** across the observed time periods."
        )
        evidence = f"Linear regression slope: {summary.get('slope', 0):.3f}, R²: {summary.get('r_squared', 0):.2f}"

        chart_payload = {
            "title": chart_title,
            "chart_type": "Line",
            "x_col": date_col,
            "y_col": metric_col,
            "agg_func": "Sum",
            "top_n": "All"
        }

        return {
            "intent": "TREND",
            "answer_text": ans,
            "evidence": evidence,
            "figure": fig,
            "data_table": ts_data.tail(10),
            "columns_used": [date_col, metric_col],
            "chart_payload": chart_payload
        }

    def _handle_correlation(self, q: str, matched_cols: List[str]) -> Dict[str, Any]:
        """Compute Pearson correlation and generate interactive scatter plot."""
        num_matched = [c for c in matched_cols if c in self.numeric_cols]
        if len(num_matched) < 2 and len(self.numeric_cols) >= 2:
            num_matched = self.numeric_cols[:2]

        if len(num_matched) < 2:
            return {
                "intent": "CORRELATION",
                "answer_text": "At least two numeric columns are required to evaluate correlation.",
                "evidence": "Insufficient numeric columns in dataset.",
                "figure": None,
                "data_table": None,
                "columns_used": [],
                "chart_payload": None
            }

        c1, c2 = num_matched[0], num_matched[1]
        s1 = self.df[c1].dropna()
        s2 = self.df[c2].dropna()
        common_idx = s1.index.intersection(s2.index)
        corr_val = float(s1.loc[common_idx].corr(s2.loc[common_idx]))

        chart_title = f"Relationship: {clean_column_name(c1)} vs {clean_column_name(c2)}"
        fig = ChartBuilder.create_scatter_plot(
            self.df, x_col=c1, y_col=c2, is_dark=self.is_dark,
            title=chart_title
        )

        strength = "strong" if abs(corr_val) >= 0.7 else ("moderate" if abs(corr_val) >= 0.4 else "weak")
        direction = "positive" if corr_val > 0 else "negative"

        ans = (
            f"The Pearson correlation between **{clean_column_name(c1)}** and **{clean_column_name(c2)}** is "
            f"**r = {corr_val:.2f}** ({strength} {direction} relationship)."
        )
        evidence = f"Pearson r = {corr_val:.4f} calculated across {len(common_idx):,} common observations"

        chart_payload = {
            "title": chart_title,
            "chart_type": "Scatter",
            "x_col": c1,
            "y_col": c2,
            "agg_func": "None",
            "top_n": "All"
        }

        return {
            "intent": "CORRELATION",
            "answer_text": ans,
            "evidence": evidence,
            "figure": fig,
            "data_table": None,
            "columns_used": [c1, c2],
            "chart_payload": chart_payload
        }

    def _handle_outliers(self, q: str, matched_cols: List[str]) -> Dict[str, Any]:
        """Detect outliers via Z-score and box plots."""
        num_candidates = [c for c in matched_cols if c in self.numeric_cols] or self.numeric_cols
        if not num_candidates:
            return {
                "intent": "OUTLIERS",
                "answer_text": "No numeric columns available to detect statistical outliers.",
                "evidence": "Outlier detection requires continuous numeric columns.",
                "figure": None,
                "data_table": None,
                "columns_used": [],
                "chart_payload": None
            }

        metric_col = num_candidates[0]
        anomalies_df = AnalysisTools.detect_anomalies(self.df, metric_col=metric_col)
        chart_title = f"Outlier Spread in {clean_column_name(metric_col)}"

        fig = ChartBuilder.create_box_plot(
            self.df, numeric_col=metric_col, is_dark=self.is_dark,
            title=chart_title
        )

        count = len(anomalies_df)
        pct = (count / len(self.df) * 100.0) if len(self.df) > 0 else 0.0

        if count > 0:
            ans = f"Detected **{count:,} outlier records** ({pct:.1f}% of data) in **{clean_column_name(metric_col)}** deviating by >3 standard deviations."
            evidence = f"Z-score threshold = 3.0. Outlier range: [{anomalies_df[metric_col].min()} to {anomalies_df[metric_col].max()}]."
        else:
            ans = f"No severe statistical outliers (>3 standard deviations) found in **{clean_column_name(metric_col)}**."
            evidence = f"All {len(self.df):,} observations fall within 3 standard deviations."

        chart_payload = {
            "title": chart_title,
            "chart_type": "Box Plot",
            "x_col": metric_col,
            "y_col": metric_col,
            "agg_func": "None",
            "top_n": "All"
        }

        return {
            "intent": "OUTLIERS",
            "answer_text": ans,
            "evidence": evidence,
            "figure": fig,
            "data_table": anomalies_df.head(10) if not anomalies_df.empty else None,
            "columns_used": [metric_col],
            "chart_payload": chart_payload
        }

    def _handle_missing(self, q: str, matched_cols: List[str]) -> Dict[str, Any]:
        """Compute missing values across all columns."""
        missing_counts = self.df.isna().sum()
        cols_missing = missing_counts[missing_counts > 0]

        if cols_missing.empty:
            return {
                "intent": "MISSING",
                "answer_text": "Great news! The dataset contains **0 missing values** across all columns.",
                "evidence": "COUNT(null cells) = 0",
                "figure": None,
                "data_table": None,
                "columns_used": [],
                "chart_payload": None
            }

        missing_df = pd.DataFrame({
            "Column": cols_missing.index,
            "Missing Count": cols_missing.values,
            "Missing %": (cols_missing.values / len(self.df) * 100.0).round(1)
        }).sort_values(by="Missing Count", ascending=False)

        top_col = missing_df.iloc[0]["Column"]
        top_cnt = missing_df.iloc[0]["Missing Count"]
        top_pct = missing_df.iloc[0]["Missing %"]

        ans = (
            f"There are **{len(cols_missing)} columns** with missing values. "
            f"The column with the most missing entries is **{top_col}** with **{top_cnt:,} nulls ({top_pct}%)**."
        )
        evidence = f"Total missing cells: {missing_counts.sum():,} across {len(self.df):,} rows"

        chart_title = "Missing Values by Column"
        fig = ChartBuilder.create_bar_chart(
            missing_df, x_col="Column", y_col="Missing Count", is_dark=self.is_dark,
            title=chart_title
        )

        return {
            "intent": "MISSING",
            "answer_text": ans,
            "evidence": evidence,
            "figure": fig,
            "data_table": missing_df,
            "columns_used": list(cols_missing.index),
            "chart_payload": None
        }

    def _handle_summary(self, q: str, matched_cols: List[str]) -> Dict[str, Any]:
        """Descriptive summary of the active dataset."""
        row_cnt = len(self.df)
        col_cnt = len(self.df.columns)
        num_cols = self.numeric_cols

        ans_parts = [
            f"The dataset contains **{row_cnt:,} records** across **{col_cnt} columns**."
        ]
        if num_cols:
            primary = num_cols[0]
            s = self.df[primary].dropna()
            ans_parts.append(
                f"Primary numerical metric **{clean_column_name(primary)}** has a cumulative sum of **{format_number(s.sum())}** and an average of **{format_number(s.mean())}**."
            )

        cat_cols = self.categorical_cols
        if cat_cols:
            cat = cat_cols[0]
            ans_parts.append(f"Primary categorical dimension is **{clean_column_name(cat)}** ({self.df[cat].nunique():,} unique categories).")

        return {
            "intent": "SUMMARY",
            "answer_text": " ".join(ans_parts),
            "evidence": f"Dataset dimensions: {row_cnt:,} rows x {col_cnt} columns",
            "figure": None,
            "data_table": self.df.head(5),
            "columns_used": list(self.df.columns[:4]),
            "chart_payload": None
        }
