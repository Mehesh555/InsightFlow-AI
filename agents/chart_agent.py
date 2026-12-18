"""
Chart Recommendation and Assembly Agent.
Examines column types, distributions, and cardinality to assemble the optimal
dashboard visualization suite without clutter, massive legends, or slow regressions.
"""
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from config.settings import settings
from core.chart_builder import ChartBuilder
from core.metrics import MetricEngine
from utils.formatting import clean_column_name
from utils.logging_config import get_logger

logger = get_logger("chart_agent")


class ChartAgent:
    """Agent that recommends and builds visualizations tailored to dataset topology."""

    def __init__(self, df: pd.DataFrame, profile: Dict[str, Any], analysis: Dict[str, Any], is_dark: bool = True):
        self.df = df
        self.profile = profile
        self.analysis = analysis
        self.is_dark = is_dark

    def run(self) -> List[Dict[str, Any]]:
        """Assemble recommended charts with rationales, strictly capped to executive limit."""
        logger.info("Executing Chart Recommendation Agent")
        charts: List[Dict[str, Any]] = []

        cat_cols = self.profile.get("categorical_columns", [])
        num_cols = self.profile.get("candidate_metrics", [])
        date_cols = self.profile.get("candidate_dates", [])
        id_cols = self.profile.get("id_columns", [])
        corr_pairs = self.analysis.get("correlation_pairs", [])

        # Filter out any lingering identifier column from categorical choices
        valid_cats = [c for c in cat_cols if c not in id_cols and 2 <= self.df[c].nunique() <= 50]
        # Prefer categories with 3-12 values for best readability
        valid_cats.sort(key=lambda c: 0 if 3 <= self.df[c].nunique() <= 12 else 1)

        # 1. Time-Series Line Chart (High priority if date exists)
        if date_cols and num_cols:
            date_col = date_cols[0]
            metric_col = num_cols[0]
            ts_data = self.analysis.get("time_series_data")
            if ts_data is not None and not ts_data.empty:
                fig = ChartBuilder.create_line_chart(
                    ts_data, date_col=date_col, metric_col=metric_col, is_dark=self.is_dark
                )
                charts.append({
                    "id": "time_series_trend",
                    "title": f"{clean_column_name(metric_col)} Trend Over Time",
                    "type": "Line Chart",
                    "rationale": f"Displays temporal trajectory and moving average of '{clean_column_name(metric_col)}'.",
                    "figure": fig,
                    "columns": [date_col, metric_col]
                })

        # 2. Category Comparison Bar Chart (Strictly valid dimensions, top 10)
        if valid_cats and num_cols:
            cat_col = valid_cats[0]
            metric_col = num_cols[0]
            is_additive = MetricEngine.is_additive_metric(metric_col)
            agg_func = "sum" if is_additive else "mean"
            agg_label = "Total" if is_additive else "Average"

            # Aggregate top 10 categories
            top_cat_df = self.df.groupby(cat_col, observed=True)[metric_col].agg(agg_func).reset_index()
            top_cat_df = top_cat_df.sort_values(by=metric_col, ascending=False).head(settings.MAX_CATEGORIES_FOR_BAR)

            fig = ChartBuilder.create_bar_chart(
                top_cat_df,
                x_col=cat_col,
                y_col=metric_col,
                orientation="v",
                title=f"{agg_label} {clean_column_name(metric_col)} by {clean_column_name(cat_col)}",
                is_dark=self.is_dark
            )
            charts.append({
                "id": "category_bar",
                "title": f"{agg_label} {clean_column_name(metric_col)} by {clean_column_name(cat_col)}",
                "type": "Bar Chart",
                "rationale": f"Compares top {len(top_cat_df)} segments of '{clean_column_name(cat_col)}'.",
                "figure": fig,
                "columns": [cat_col, metric_col]
            })

        # 3. Numeric Distribution Histogram
        if num_cols:
            metric_col = num_cols[0]
            fig = ChartBuilder.create_histogram(
                self.df, col=metric_col, is_dark=self.is_dark
            )
            charts.append({
                "id": "distribution_hist",
                "title": f"Distribution of {clean_column_name(metric_col)}",
                "type": "Histogram",
                "rationale": f"Reveals skewness and spread for '{clean_column_name(metric_col)}'.",
                "figure": fig,
                "columns": [metric_col]
            })

        # 4. Box Plot for Outlier & Spread Analysis across top categories
        if valid_cats and num_cols and len(charts) < settings.MAX_EXECUTIVE_CHARTS:
            cat_col = valid_cats[0]
            metric_col = num_cols[0]
            fig = ChartBuilder.create_box_plot(
                self.df, numeric_col=metric_col, category_col=cat_col, is_dark=self.is_dark
            )
            charts.append({
                "id": "spread_box",
                "title": f"{clean_column_name(metric_col)} Spread across {clean_column_name(cat_col)}",
                "type": "Box Plot",
                "rationale": f"Quartile boundaries and outlier points across leading '{clean_column_name(cat_col)}' groups.",
                "figure": fig,
                "columns": [cat_col, metric_col]
            })

        # 5. Scatter Plot for Strongest Statistically Significant Correlation Pair
        if corr_pairs and len(charts) < settings.MAX_EXECUTIVE_CHARTS:
            # Pick pair with absolute correlation >= 0.35 and non-ID columns
            notable_pairs = [
                p for p in corr_pairs
                if p["abs_correlation"] >= 0.35 and p["col1"] not in id_cols and p["col2"] not in id_cols
            ]
            if notable_pairs:
                top_pair = notable_pairs[0]
                c1, c2 = top_pair["col1"], top_pair["col2"]
                # Only use color if low cardinality dimension (<= 5 values)
                color_cand = [c for c in valid_cats if 2 <= self.df[c].nunique() <= 5]
                color_c = color_cand[0] if color_cand else None

                fig = ChartBuilder.create_scatter_plot(
                    self.df, x_col=c1, y_col=c2, color_col=color_c, is_dark=self.is_dark
                )
                charts.append({
                    "id": "correlation_scatter",
                    "title": f"{clean_column_name(c1)} vs {clean_column_name(c2)}",
                    "type": "Scatter Plot",
                    "rationale": f"Strong association (Pearson r = {top_pair['correlation']:.2f}, {top_pair['relationship']}).",
                    "figure": fig,
                    "columns": [c1, c2]
                })

        # 6. Donut Chart for Low-Cardinality Category (2 to 6 unique values)
        low_card_cats = [c for c in valid_cats if 2 <= self.df[c].nunique() <= 6]
        if low_card_cats and len(charts) < settings.MAX_EXECUTIVE_CHARTS:
            donut_cat = low_card_cats[0]
            val_col = num_cols[0] if num_cols else None
            is_additive = MetricEngine.is_additive_metric(val_col) if val_col else False

            if val_col and is_additive:
                donut_df = self.df.groupby(donut_cat, observed=True)[val_col].sum().reset_index()
            else:
                donut_df = self.df[donut_cat].value_counts().reset_index()
                donut_df.columns = [donut_cat, "count"]
                val_col = "count"

            fig = ChartBuilder.create_donut_chart(
                donut_df, names_col=donut_cat, values_col=val_col, is_dark=self.is_dark
            )
            charts.append({
                "id": "composition_donut",
                "title": f"Distribution by {clean_column_name(donut_cat)}",
                "type": "Donut Chart",
                "rationale": f"Proportional composition across segments of '{clean_column_name(donut_cat)}'.",
                "figure": fig,
                "columns": [donut_cat]
            })

        # 7. Correlation Heatmap (only if >= 3 numeric measures and not enough charts)
        corr_matrix = self.analysis.get("correlation_matrix")
        if (
            corr_matrix is not None
            and not corr_matrix.empty
            and len(corr_matrix.columns) >= 3
            and len(charts) < settings.MAX_EXECUTIVE_CHARTS
        ):
            fig = ChartBuilder.create_correlation_heatmap(corr_matrix, is_dark=self.is_dark)
            charts.append({
                "id": "correlation_heatmap",
                "title": "Feature Correlation Heatmap",
                "type": "Heatmap",
                "rationale": "Evaluates linear dependencies across numeric dimensions.",
                "figure": fig,
                "columns": list(corr_matrix.columns)
            })

        # Ensure executive dashboard displays at most 5 charts
        return charts[:settings.MAX_EXECUTIVE_CHARTS]
