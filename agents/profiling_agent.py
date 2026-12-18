"""
Profiling Agent.
Understands structural semantics, data types, dimensions, and distribution properties.
Separates identifiers from true categorical dimensions and continuous measures.
"""
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np
from core.analysis_tools import AnalysisTools
from core.validators import is_identifier_column, is_ignorable_numeric_measure, classify_column_role
from utils.logging_config import get_logger

logger = get_logger("profiling_agent")


class ProfilingAgent:
    """Autonomous agent for dataset structural profiling."""

    def __init__(self, df: pd.DataFrame, metadata: Dict[str, Any]):
        self.df = df
        self.metadata = metadata

    def run(self) -> Dict[str, Any]:
        """Execute full profiling inspection."""
        logger.info(f"Profiling dataset '{self.metadata.get('filename')}' with shape {self.df.shape}")

        total_rows = len(self.df)
        raw_numeric = self.df.select_dtypes(include=[np.number]).columns.tolist()
        raw_categorical = self.df.select_dtypes(include=["object", "string", "category"]).columns.tolist()
        datetime_cols = self.df.select_dtypes(include=["datetime64"]).columns.tolist()
        bool_cols = self.df.select_dtypes(include=["bool"]).columns.tolist()

        # Isolate identifier columns
        id_columns = [
            c for c in self.df.columns
            if is_identifier_column(self.df[c], str(c), total_rows)
        ]

        # Filter categorical dimensions (strictly excluding identifiers and cardinality > 50)
        categorical_dims = [
            c for c in raw_categorical
            if c not in id_columns and 2 <= self.df[c].nunique() <= 50
        ]

        # High cardinality categories (e.g. City, Model)
        high_cardinality_dims = [
            c for c in raw_categorical
            if c not in id_columns and self.df[c].nunique() > 50
        ]

        # Compute descriptive statistics for all numeric columns
        stats_df = AnalysisTools.get_descriptive_stats(self.df, raw_numeric)

        # Detect primary target metrics (excluding identifiers, year numbers, and postal codes)
        candidate_metrics = self._rank_metric_candidates(raw_numeric, id_columns)

        # Detect primary date column
        candidate_dates = datetime_cols

        return {
            "row_count": total_rows,
            "col_count": len(self.df.columns),
            "numeric_columns": raw_numeric,
            "categorical_columns": categorical_dims,
            "high_cardinality_columns": high_cardinality_dims,
            "datetime_columns": datetime_cols,
            "boolean_columns": bool_cols,
            "id_columns": id_columns,
            "candidate_metrics": candidate_metrics,
            "candidate_dates": candidate_dates,
            "descriptive_stats": stats_df,
            "has_time_series": len(datetime_cols) > 0,
            "has_numeric_metrics": len(candidate_metrics) > 0,
            "has_categories": len(categorical_dims) > 0
        }

    def _rank_metric_candidates(self, numeric_cols: List[str], id_columns: List[str]) -> List[str]:
        """Rank numeric columns by business relevance and variance, excluding IDs and years."""
        ranked = []
        for col in numeric_cols:
            if col in id_columns:
                continue
            if is_ignorable_numeric_measure(self.df[col], str(col)):
                continue
            if self.df[col].nunique() <= 1:
                continue
            ranked.append(col)

        # Prefer core business measures if present
        business_keywords = [
            "revenue", "sales", "price", "profit", "amount", "cost", "salary",
            "spend", "visits", "units", "quantity", "volume", "mileage", "score"
        ]
        ranked.sort(key=lambda c: 0 if any(k in str(c).lower() for k in business_keywords) else 1)
        return ranked if ranked else [c for c in numeric_cols if c not in id_columns]
