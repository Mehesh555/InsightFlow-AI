"""
Analysis Agent.
Discovers relationships, group-by breakdowns, time-series dynamics, and statistical anomalies.
"""
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np
from core.analysis_tools import AnalysisTools
from utils.logging_config import get_logger

logger = get_logger("analysis_agent")


class AnalysisAgent:
    """Agent orchestrating deep analytical computations across dimensions."""

    def __init__(self, df: pd.DataFrame, profile: Dict[str, Any]):
        self.df = df
        self.profile = profile

    def run(self) -> Dict[str, Any]:
        """Execute comprehensive analytical sweeps."""
        logger.info("Executing analytical exploration agent")

        # 1. Correlations
        corr_matrix, corr_pairs = AnalysisTools.get_correlations(self.df)

        # 2. Group-By breakdowns across top categorical vs primary metric
        group_breakdowns = []
        cat_cols = self.profile.get("categorical_columns", [])
        num_cols = self.profile.get("candidate_metrics", [])

        if cat_cols and num_cols:
            primary_cat = cat_cols[0]
            primary_num = num_cols[0]
            from core.metrics import MetricEngine
            agg_func = "sum" if MetricEngine.is_additive_metric(primary_num) else "mean"
            grouped_df, summary = AnalysisTools.run_groupby_aggregation(
                self.df, group_col=primary_cat, metric_col=primary_num, agg_func=agg_func, top_n=10
            )
            group_breakdowns.append({
                "category": primary_cat,
                "metric": primary_num,
                "data": grouped_df,
                "summary": summary
            })

            # If there's a second categorical column, analyze it too
            if len(cat_cols) > 1:
                sec_cat = cat_cols[1]
                grouped_df2, summary2 = AnalysisTools.run_groupby_aggregation(
                    self.df, group_col=sec_cat, metric_col=primary_num, agg_func="mean", top_n=10
                )
                group_breakdowns.append({
                    "category": sec_cat,
                    "metric": primary_num,
                    "data": grouped_df2,
                    "summary": summary2
                })

        # 3. Time-Series Dynamics
        ts_data = pd.DataFrame()
        ts_summary = {}
        date_cols = self.profile.get("candidate_dates", [])
        if date_cols and num_cols:
            primary_date = date_cols[0]
            primary_num = num_cols[0]
            ts_data, ts_summary = AnalysisTools.analyze_time_series(
                self.df, date_col=primary_date, metric_col=primary_num
            )

        # 4. Anomaly Detection
        anomalies_found = []
        if num_cols:
            for col in num_cols[:2]:
                anom_df = AnalysisTools.detect_anomalies(self.df, metric_col=col, threshold_std=3.0)
                if not anom_df.empty:
                    anomalies_found.append({
                        "metric": col,
                        "count": len(anom_df),
                        "percentage": round(len(anom_df) / len(self.df) * 100.0, 2),
                        "sample": anom_df.head(5)
                    })

        return {
            "correlation_matrix": corr_matrix,
            "correlation_pairs": corr_pairs,
            "group_breakdowns": group_breakdowns,
            "time_series_data": ts_data,
            "time_series_summary": ts_summary,
            "anomalies": anomalies_found
        }
