"""
Insight Generation Agent.
Synthesizes analytical observations into executive narratives, grounded findings,
anomaly flags, data caveats, and suggested follow-up investigations.
"""
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np

from config.settings import settings
from utils.formatting import clean_column_name, format_number, format_delta
from utils.logging_config import get_logger

logger = get_logger("insight_agent")


class InsightAgent:
    """Agent that produces grounded analytical narratives from deterministic statistics."""

    def __init__(
        self,
        df: pd.DataFrame,
        profile: Dict[str, Any],
        quality: Dict[str, Any],
        kpis: List[Dict[str, Any]],
        analysis: Dict[str, Any]
    ):
        self.df = df
        self.profile = profile
        self.quality = quality
        self.kpis = kpis
        self.analysis = analysis

    def run(self) -> Dict[str, Any]:
        """Generate structured insights, caveats, and recommendations."""
        logger.info("Executing Insight Generation Agent")

        executive_summary = self._build_executive_summary()
        key_findings = self._build_key_findings()
        trend_insights = self._build_trend_insights()
        anomaly_insights = self._build_anomaly_insights()
        data_limitations = self._build_data_limitations()
        suggested_questions = self._build_suggested_questions()

        return {
            "executive_summary": executive_summary,
            "key_findings": key_findings,
            "trend_insights": trend_insights,
            "anomaly_insights": anomaly_insights,
            "data_limitations": data_limitations,
            "suggested_questions": suggested_questions
        }

    def _build_executive_summary(self) -> str:
        """Synthesize high-level executive summary grounded in metrics."""
        row_cnt = len(self.df)
        col_cnt = len(self.df.columns)
        q_score = self.quality.get("quality_score", 100.0)

        summary_parts = [
            f"The analyzed dataset contains {row_cnt:,} records across {col_cnt} attributes with an overall Data Quality Score of {q_score}/100."
        ]

        # Top metric highlight
        num_cols = self.profile.get("candidate_metrics", [])
        if num_cols:
            top_m = num_cols[0]
            from core.metrics import MetricEngine
            pfx, sfx = MetricEngine.get_unit_formatting(top_m)
            is_additive = MetricEngine.is_additive_metric(top_m)
            m_sum = float(self.df[top_m].dropna().sum())
            m_mean = float(self.df[top_m].dropna().mean())
            if is_additive:
                summary_parts.append(
                    f"Cumulative '{clean_column_name(top_m)}' totals {pfx}{format_number(m_sum)}{sfx} with an average of {pfx}{format_number(m_mean)}{sfx} per observation."
                )
            else:
                summary_parts.append(
                    f"Primary metric '{clean_column_name(top_m)}' averages {pfx}{format_number(m_mean)}{sfx} per observation."
                )

        # Time-series trend highlight
        ts_summary = self.analysis.get("time_series_summary", {})
        if ts_summary and "direction" in ts_summary:
            growth_pct = ts_summary.get("overall_growth_pct", 0.0)
            summary_parts.append(
                f"Temporal trend displays a {ts_summary['direction'].lower()} trajectory ({format_delta(growth_pct / 100.0)}) over the observed span."
            )

        # Quality note
        missing_pct = self.quality.get("missing_summary", {}).get("overall_missing_pct", 0.0)
        dupes = self.quality.get("duplicate_summary", {}).get("duplicate_rows_count", 0)
        if missing_pct > 5.0 or dupes > 0:
            summary_parts.append(
                f"Data hygiene requires attention: {missing_pct:.1f}% missing cell rate and {dupes} duplicate rows detected."
            )
        else:
            summary_parts.append("Data hygiene is robust with negligible missingness and zero duplicate rows.")

        return " ".join(summary_parts)

    def _build_key_findings(self) -> List[Dict[str, Any]]:
        findings = []

        # 1. Top Category Concentration
        group_breakdowns = self.analysis.get("group_breakdowns", [])
        if group_breakdowns:
            primary_bg = group_breakdowns[0]
            summ = primary_bg["summary"]
            if summ.get("top_category"):
                top_cat = summ["top_category"]
                top_val = summ["top_value"]
                cat_col = summ["group_column"]
                metric_col = summ["metric_column"]
                tot_val = float(primary_bg["data"][metric_col].sum())
                share_pct = (top_val / tot_val * 100.0) if tot_val > 0 else 0.0

                findings.append({
                    "category": "Concentration & Leaders",
                    "title": f"Category Dominance in '{clean_column_name(cat_col)}'",
                    "description": f"The '{top_cat}' segment generated {format_number(top_val)}, representing {share_pct:.1f}% of total {clean_column_name(metric_col)}.",
                    "evidence": f"SUM({metric_col}) for '{top_cat}' = {top_val:,.2f} of total {tot_val:,.2f}",
                    "severity": "positive"
                })

                if summ.get("bottom_category") and summ["bottom_category"] != top_cat:
                    findings.append({
                        "category": "Lowest Performing Segment",
                        "title": f"Lowest Trailing Segment: '{summ['bottom_category']}'",
                        "description": f"The lowest output was recorded by '{summ['bottom_category']}' at {format_number(summ['bottom_value'])}.",
                        "evidence": f"MIN({metric_col}) grouped by {cat_col} = {summ['bottom_value']:,.2f}",
                        "severity": "info"
                    })

        # 2. Key Statistical Correlations
        corr_pairs = self.analysis.get("correlation_pairs", [])
        if corr_pairs:
            top_corr = corr_pairs[0]
            findings.append({
                "category": "Inter-Variable Dynamics",
                "title": f"{top_corr['relationship']} Correlation Detected",
                "description": f"A notable correlation exists between '{clean_column_name(top_corr['col1'])}' and '{clean_column_name(top_corr['col2'])}' with Pearson coefficient r = {top_corr['correlation']:.2f}.",
                "evidence": f"Pearson r = {top_corr['correlation']}, p-value = {top_corr['p_value']}",
                "severity": "info" if top_corr['abs_correlation'] < 0.7 else "highlight"
            })

        # 3. Distribution & Skewness
        stats_df = self.profile.get("descriptive_stats")
        if stats_df is not None and not stats_df.empty:
            num_cols = self.profile.get("candidate_metrics", [])
            if num_cols:
                top_col = num_cols[0]
                if top_col in stats_df.index:
                    skew = stats_df.loc[top_col, "Skewness"]
                    mean_val = stats_df.loc[top_col, "Mean"]
                    med_val = stats_df.loc[top_col, "Median"]
                    skew_type = "right-skewed (positive skew)" if skew > 0.5 else ("left-skewed (negative skew)" if skew < -0.5 else "symmetrically distributed")

                    findings.append({
                        "category": "Distributional Shape",
                        "title": f"Distribution Profile for '{clean_column_name(top_col)}'",
                        "description": f"Data is {skew_type} (Skewness: {skew:.2f}). Median ({format_number(med_val)}) diverges from Mean ({format_number(mean_val)}).",
                        "evidence": f"Skewness = {skew:.2f}, Mean = {mean_val:,.2f}, Median = {med_val:,.2f}",
                        "severity": "neutral"
                    })

        return findings

    def _build_trend_insights(self) -> List[Dict[str, Any]]:
        insights = []
        ts_summary = self.analysis.get("time_series_summary", {})
        if ts_summary and "direction" in ts_summary:
            growth_pct = ts_summary.get("overall_growth_pct", 0.0)
            r2 = ts_summary.get("r_squared", 0.0)
            insights.append({
                "title": f"{ts_summary['direction']} Secular Trend",
                "description": f"Observed time series demonstrates a net {format_delta(growth_pct / 100.0)} change with a linear fit coefficient of R² = {r2:.2f}.",
                "evidence": f"Slope = {ts_summary['slope']:.3f}, First period = {ts_summary['first_period_val']:,.2f}, Latest period = {ts_summary['latest_period_val']:,.2f}"
            })
        return insights

    def _build_anomaly_insights(self) -> List[Dict[str, Any]]:
        insights = []
        anomalies = self.analysis.get("anomalies", [])
        for anom in anomalies:
            insights.append({
                "title": f"Outliers in '{clean_column_name(anom['metric'])}'",
                "description": f"Detected {anom['count']:,} data points ({anom['percentage']}% of records) deviating by more than 3 standard deviations from the population mean.",
                "evidence": f"Z-score threshold = 3.0, Anomaly count = {anom['count']}"
            })
        return insights

    def _build_data_limitations(self) -> List[str]:
        limitations = []
        row_cnt = len(self.df)

        if row_cnt < 100:
            limitations.append(f"Small sample size ({row_cnt} rows). Statistical significance tests and projections carry higher margins of error.")

        missing_pct = self.quality.get("missing_summary", {}).get("overall_missing_pct", 0.0)
        if missing_pct > 10.0:
            limitations.append(f"Elevated missing value rate ({missing_pct:.1f}%). Findings may exhibit non-response or observational bias.")

        if not self.profile.get("has_time_series"):
            limitations.append("No chronological or datetime column identified. Analysis is restricted to cross-sectional snapshot comparisons.")

        limitations.append("Correlation does not imply causation. Inferences should be validated against domain hypotheses.")
        return limitations

    def _build_suggested_questions(self) -> List[str]:
        questions = []
        cat_cols = self.profile.get("categorical_columns", [])
        num_cols = self.profile.get("candidate_metrics", [])
        date_cols = self.profile.get("candidate_dates", [])

        if cat_cols and num_cols:
            questions.append(f"Which {clean_column_name(cat_cols[0])} has the highest average {clean_column_name(num_cols[0])}?")
            questions.append(f"Compare the top 5 {clean_column_name(cat_cols[0])} categories")

        if date_cols and num_cols:
            questions.append(f"Show the trend of {clean_column_name(num_cols[0])} over time")

        if len(num_cols) >= 2:
            questions.append(f"What is the correlation between {clean_column_name(num_cols[0])} and {clean_column_name(num_cols[1])}?")

        questions.append("What are the most significant outliers in the dataset?")
        questions.append("Which records contain missing values?")

        return questions[:6]
