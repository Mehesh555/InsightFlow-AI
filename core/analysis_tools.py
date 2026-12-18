"""
Safe deterministic analytical calculation tools.
Powers statistical summaries, correlations, group-bys, time-series,
anomaly explanations, and natural language question execution.
"""
from typing import Dict, List, Any, Optional, Tuple
import pandas as pd
import numpy as np
from scipy import stats

from utils.formatting import clean_column_name, format_number
from utils.logging_config import get_logger

logger = get_logger("analysis_tools")


class AnalysisTools:
    """Safe analytical engine for tabular computations."""

    @staticmethod
    def get_descriptive_stats(df: pd.DataFrame, columns: Optional[List[str]] = None) -> pd.DataFrame:
        """Compute detailed descriptive statistics for numeric columns."""
        numeric_df = df.select_dtypes(include=[np.number])
        if columns:
            valid_cols = [c for c in columns if c in numeric_df.columns]
            numeric_df = numeric_df[valid_cols]

        if numeric_df.empty:
            return pd.DataFrame()

        stats_dict = {}
        for col in numeric_df.columns:
            s = numeric_df[col].dropna()
            if len(s) == 0:
                continue

            q25 = float(s.quantile(0.25))
            q75 = float(s.quantile(0.75))
            iqr = q75 - q25

            stats_dict[col] = {
                "Count": int(len(s)),
                "Mean": float(s.mean()),
                "Std Dev": float(s.std(ddof=1)) if len(s) > 1 else 0.0,
                "Min": float(s.min()),
                "25% (Q1)": q25,
                "Median": float(s.median()),
                "75% (Q3)": q75,
                "Max": float(s.max()),
                "IQR": iqr,
                "Skewness": float(s.skew()) if len(s) > 2 else 0.0,
                "Kurtosis": float(s.kurtosis()) if len(s) > 3 else 0.0
            }

        return pd.DataFrame(stats_dict).T

    @staticmethod
    def get_correlations(
        df: pd.DataFrame,
        method: str = "pearson"
    ) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
        """
        Compute correlation matrix and extract noteworthy correlations
        with statistical significance testing.
        """
        numeric_df = df.select_dtypes(include=[np.number])
        if len(numeric_df.columns) < 2:
            return pd.DataFrame(), []

        # Drop columns with 0 variance
        valid_cols = [c for c in numeric_df.columns if numeric_df[c].nunique() > 1]
        if len(valid_cols) < 2:
            return pd.DataFrame(), []

        clean_sub = numeric_df[valid_cols].dropna()
        if len(clean_sub) < 5:
            clean_sub = numeric_df[valid_cols]

        corr_matrix = clean_sub.corr(method=method)

        # Extract top pairs
        pairs = []
        cols = valid_cols
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                col1 = cols[i]
                col2 = cols[j]
                val = corr_matrix.loc[col1, col2]
                if pd.notna(val):
                    val_float = float(val)
                    # Compute p-value
                    s1 = clean_sub[col1].dropna()
                    s2 = clean_sub[col2].dropna()
                    common_idx = s1.index.intersection(s2.index)
                    p_val = None
                    if len(common_idx) > 3:
                        try:
                            _, p_val = stats.pearsonr(s1.loc[common_idx], s2.loc[common_idx])
                        except Exception:
                            p_val = None

                    strength = "Strong" if abs(val_float) >= 0.7 else ("Moderate" if abs(val_float) >= 0.4 else "Weak")
                    direction = "Positive" if val_float > 0 else "Negative"

                    pairs.append({
                        "col1": col1,
                        "col2": col2,
                        "correlation": round(val_float, 3),
                        "abs_correlation": abs(val_float),
                        "p_value": round(p_val, 4) if p_val is not None else None,
                        "relationship": f"{strength} {direction}",
                        "is_significant": bool(p_val < 0.05) if p_val is not None else False
                    })

        # Sort by absolute correlation descending
        pairs.sort(key=lambda x: x["abs_correlation"], reverse=True)
        return corr_matrix, pairs

    @staticmethod
    def run_groupby_aggregation(
        df: pd.DataFrame,
        group_col: str,
        metric_col: str,
        agg_func: str = "sum",
        top_n: int = 10
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Group by categorical dimension and aggregate numeric column.
        Computes percentages and identifies top/bottom categories.
        """
        if group_col not in df.columns or metric_col not in df.columns:
            raise ValueError(f"Invalid columns: {group_col}, {metric_col}")

        # Clean subset
        sub = df[[group_col, metric_col]].dropna()
        if sub.empty:
            return pd.DataFrame(), {}

        func_map = {
            "sum": "sum",
            "mean": "mean",
            "median": "median",
            "count": "count",
            "min": "min",
            "max": "max",
            "std": "std"
        }
        func = func_map.get(agg_func.lower(), "sum")

        grouped = sub.groupby(group_col, observed=True)[metric_col].agg(func).reset_index()
        grouped.columns = [group_col, metric_col]

        # Sort descending
        grouped = grouped.sort_values(by=metric_col, ascending=False).reset_index(drop=True)

        total_agg = float(grouped[metric_col].sum()) if func == "sum" else float(grouped[metric_col].mean())
        top_category = str(grouped.iloc[0][group_col]) if len(grouped) > 0 else None
        top_value = float(grouped.iloc[0][metric_col]) if len(grouped) > 0 else 0.0
        bottom_category = str(grouped.iloc[-1][group_col]) if len(grouped) > 0 else None
        bottom_value = float(grouped.iloc[-1][metric_col]) if len(grouped) > 0 else 0.0

        summary = {
            "total_categories": len(grouped),
            "top_category": top_category,
            "top_value": top_value,
            "bottom_category": bottom_category,
            "bottom_value": bottom_value,
            "agg_function": func,
            "group_column": group_col,
            "metric_column": metric_col
        }

        # Return top N
        return grouped.head(top_n), summary

    @staticmethod
    def analyze_time_series(
        df: pd.DataFrame,
        date_col: str,
        metric_col: str,
        freq: str = "ME"
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Resample and analyze time-series metrics: trend slope, seasonality, growth.
        """
        if date_col not in df.columns or metric_col not in df.columns:
            return pd.DataFrame(), {}

        sub = df[[date_col, metric_col]].dropna().copy()
        if len(sub) < 4:
            return pd.DataFrame(), {}

        # Ensure datetime
        sub[date_col] = pd.to_datetime(sub[date_col], errors='coerce')
        sub = sub.dropna(subset=[date_col]).sort_values(by=date_col)

        # Detect appropriate frequency if default
        date_range = sub[date_col].max() - sub[date_col].min()
        if date_range.days <= 14:
            resample_freq = "D"
        elif date_range.days <= 120:
            resample_freq = "W"
        else:
            resample_freq = "ME"

        try:
            ts = sub.set_index(date_col).resample(resample_freq)[metric_col].sum().reset_index()
        except Exception:
            ts = sub.set_index(date_col).resample("M")[metric_col].sum().reset_index()

        # Rolling average
        window = min(3, max(1, len(ts) // 4))
        ts["rolling_avg"] = ts[metric_col].rolling(window=window, min_periods=1).mean()

        # Linear trend calculation
        trend_summary = {}
        if len(ts) >= 3:
            x = np.arange(len(ts))
            y = ts[metric_col].values
            slope, intercept, r_value, p_value, _ = stats.linregress(x, y)
            direction = "Upward" if slope > 0 else ("Downward" if slope < 0 else "Flat")
            trend_summary = {
                "slope": float(slope),
                "r_squared": float(r_value ** 2),
                "p_value": float(p_value),
                "direction": direction,
                "is_significant": bool(p_value < 0.05),
                "first_period_val": float(y[0]),
                "latest_period_val": float(y[-1]),
                "overall_growth_pct": float(((y[-1] - y[0]) / abs(y[0]) * 100.0) if y[0] != 0 else 0.0)
            }

        return ts, trend_summary

    @staticmethod
    def detect_anomalies(
        df: pd.DataFrame,
        metric_col: str,
        threshold_std: float = 3.0
    ) -> pd.DataFrame:
        """Find rows containing statistical anomalies for a given numeric column."""
        if metric_col not in df.columns or not pd.api.types.is_numeric_dtype(df[metric_col]):
            return pd.DataFrame()

        s = df[metric_col].dropna()
        if len(s) < 10:
            return pd.DataFrame()

        mean = float(s.mean())
        std = float(s.std(ddof=1))
        if std == 0:
            return pd.DataFrame()

        # Z-score filter
        z_scores = (df[metric_col] - mean) / std
        anomaly_mask = z_scores.abs() > threshold_std

        anomalies_df = df[anomaly_mask].copy()
        if not anomalies_df.empty:
            anomalies_df["_z_score"] = z_scores[anomaly_mask].round(2)
            anomalies_df["_anomaly_reason"] = anomalies_df.apply(
                lambda r: f"Value {r[metric_col]} is {abs(r['_z_score'])} std deviations {'above' if r['_z_score'] > 0 else 'below'} mean ({mean:.1f})",
                axis=1
            )

        return anomalies_df
