"""
Dynamic KPI and statistical metrics calculation engine.
Automatically selects relevant business or statistical metrics according
to dataset schema without assuming specific column names or treating IDs as metrics.
"""
from typing import Dict, List, Any, Optional, Tuple
import pandas as pd
import numpy as np

from utils.formatting import format_number, format_percentage, format_delta, clean_column_name
from core.validators import is_identifier_column, is_ignorable_numeric_measure
from utils.logging_config import get_logger

logger = get_logger("metrics")


class KPICard:
    """Represents a computed KPI card with full calculation transparency."""

    def __init__(
        self,
        title: str,
        value: str,
        raw_value: Any,
        explanation: str,
        calculation_method: str,
        delta: Optional[str] = None,
        delta_raw: Optional[float] = None,
        delta_label: Optional[str] = None,
        icon: str = "activity",
        aggregation_type: str = "COUNT",
        tooltip: Optional[str] = None
    ):
        self.title = title
        self.value = value
        self.raw_value = raw_value
        self.explanation = explanation
        self.calculation_method = calculation_method
        self.delta = delta
        self.delta_raw = delta_raw
        self.delta_label = delta_label
        self.icon = icon
        self.aggregation_type = aggregation_type
        self.tooltip = tooltip or explanation

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "value": self.value,
            "raw_value": self.raw_value,
            "explanation": self.explanation,
            "calculation_method": self.calculation_method,
            "delta": self.delta,
            "delta_raw": self.delta_raw,
            "delta_label": self.delta_label,
            "icon": self.icon,
            "aggregation_type": self.aggregation_type,
            "tooltip": self.tooltip
        }


class MetricEngine:
    """Computes dynamic KPIs and statistical metrics on any DataFrame."""

    ADDITIVE_KEYWORDS = [
        "revenue", "sales", "profit", "volume", "quantity", "units",
        "spend", "budget", "cost", "visits", "orders", "clicks", "amount"
    ]

    @classmethod
    def get_unit_formatting(cls, col_name: str) -> Tuple[str, str]:
        """Infer appropriate currency prefix or unit suffix based on column semantics."""
        col_l = str(col_name).lower()

        if "$" in col_l or "usd" in col_l:
            return "$", ""
        if "lakh" in col_l:
            return "", " Lakh"
        if "inr" in col_l or "rs" in col_l or "₹" in col_l:
            return "₹", ""
        if "eur" in col_l or "€" in col_l:
            return "€", ""
        if "gbp" in col_l or "£" in col_l:
            return "£", ""
        if "%" in col_l or "pct" in col_l or "percentage" in col_l or "rate" in col_l:
            return "", "%"

        return "", ""

    @classmethod
    def is_additive_metric(cls, col_name: str) -> bool:
        """Check if summing this column makes intuitive business sense."""
        col_l = str(col_name).lower()
        # Non-additive metrics: price, salary, rating, age, mileage, score, etc.
        non_additive = ["price", "salary", "rating", "score", "age", "mileage", "kmpl", "cc", "power", "efficiency", "ratio", "rate", "percent"]
        if any(na in col_l for na in non_additive):
            return False
        return any(k in col_l for k in cls.ADDITIVE_KEYWORDS)

    @classmethod
    def generate_kpis(
        cls,
        df: pd.DataFrame,
        primary_metric: Optional[str] = None,
        target_date: Optional[str] = None
    ) -> List[KPICard]:
        """
        Dynamically synthesize 4 to 6 relevant KPI cards based on available data.
        Never fabricates metrics; explains exact formulas and calculations.
        """
        kpis: List[KPICard] = []
        if df is None or df.empty:
            return kpis

        row_count = len(df)
        col_count = len(df.columns)

        # 1. Total Volume / Records
        kpis.append(KPICard(
            title="Total Records",
            value=f"{row_count:,}",
            raw_value=row_count,
            explanation="Total active observations in the current dataset view.",
            calculation_method=f"COUNT(rows) = {row_count:,}",
            icon="database",
            aggregation_type="COUNT"
        ))

        # Detect columns, strictly excluding identifiers and non-measures
        raw_numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        raw_categorical_cols = df.select_dtypes(include=["object", "string", "category"]).columns.tolist()
        datetime_cols = df.select_dtypes(include=["datetime64"]).columns.tolist()

        # Filter out identifiers and non-measure columns
        usable_numeric = [
            c for c in raw_numeric_cols
            if not is_identifier_column(df[c], str(c), row_count) and not is_ignorable_numeric_measure(df[c], str(c))
        ]
        if not usable_numeric:
            # Fallback to any numeric column with variance
            usable_numeric = [c for c in raw_numeric_cols if df[c].nunique() > 1]

        # Valid categorical dimensions (exclude identifiers and fields with cardinality > 50)
        usable_categorical = [
            c for c in raw_categorical_cols
            if not is_identifier_column(df[c], str(c), row_count) and 2 <= df[c].nunique() <= 50
        ]

        # Select primary metric
        selected_metric = primary_metric if (primary_metric and primary_metric in usable_numeric) else None
        if not selected_metric and usable_numeric:
            # Prefer business additive metrics first, then measures with highest variance
            additive_candidates = [c for c in usable_numeric if cls.is_additive_metric(c)]
            selected_metric = additive_candidates[0] if additive_candidates else usable_numeric[0]

        # Select primary date
        selected_date = target_date if (target_date and target_date in datetime_cols) else None
        if not selected_date and datetime_cols:
            selected_date = datetime_cols[0]

        # 2. Distinct Entities KPI (e.g. Sale ID, Customer ID, Patient ID, VIN)
        id_candidates = [
            c for c in df.columns
            if is_identifier_column(df[c], str(c), row_count) or any(k in str(c).lower() for k in ["id", "code", "vin", "key", "number"])
        ]
        if id_candidates:
            id_col = id_candidates[0]
            unique_ids = int(df[id_col].nunique())
            id_clean = clean_column_name(id_col)
            kpis.append(KPICard(
                title=f"Distinct {id_clean}s",
                value=f"{unique_ids:,}",
                raw_value=unique_ids,
                explanation=f"Count of unique distinct entities identified in '{id_clean}'.",
                calculation_method=f"COUNT(DISTINCT {id_col}) = {unique_ids:,}",
                icon="users",
                aggregation_type="DISTINCT"
            ))

        # 3. Data Completeness Rate
        total_cells = row_count * col_count
        non_null_cells = int(df.notna().sum().sum())
        completeness_pct = (non_null_cells / total_cells * 100.0) if total_cells > 0 else 100.0
        kpis.append(KPICard(
            title="Data Completeness",
            value=f"{completeness_pct:.1f}%",
            raw_value=completeness_pct,
            explanation="Proportion of populated data cells across all attributes.",
            calculation_method=f"Non-null cells ({non_null_cells:,}) / Total cells ({total_cells:,})",
            icon="check-circle",
            aggregation_type="RATIO"
        ))

        # 4. Primary Metric KPIs (Averages, Totals, Growth)
        if selected_metric:
            s_metric = df[selected_metric].dropna()
            if len(s_metric) > 0:
                prefix, suffix = cls.get_unit_formatting(selected_metric)
                col_clean = clean_column_name(selected_metric)
                is_additive = cls.is_additive_metric(selected_metric)

                metric_sum = float(s_metric.sum())
                metric_mean = float(s_metric.mean())
                metric_median = float(s_metric.median())

                # Chronological calendar comparison (only if valid dates exist with span)
                growth_delta_str = None
                growth_delta_val = None
                delta_label = None

                if selected_date and len(df[selected_date].dropna()) >= 10:
                    valid_dt_df = df.dropna(subset=[selected_date, selected_metric]).sort_values(by=selected_date)
                    min_d = valid_dt_df[selected_date].min()
                    max_d = valid_dt_df[selected_date].max()
                    if min_d < max_d:
                        mid_date = min_d + (max_d - min_d) / 2
                        p1_data = valid_dt_df[valid_dt_df[selected_date] < mid_date][selected_metric]
                        p2_data = valid_dt_df[valid_dt_df[selected_date] >= mid_date][selected_metric]
                        if len(p1_data) > 0 and len(p2_data) > 0:
                            v1 = float(p1_data.sum() if is_additive else p1_data.mean())
                            v2 = float(p2_data.sum() if is_additive else p2_data.mean())
                            if v1 != 0:
                                growth_delta_val = ((v2 - v1) / abs(v1)) * 100.0
                                growth_delta_str = format_delta(growth_delta_val / 100.0)
                                delta_label = "2nd Half vs 1st Half"

                if is_additive:
                    # Metric Total KPI
                    kpis.append(KPICard(
                        title=f"Total {col_clean}",
                        value=f"{prefix}{format_number(metric_sum)}{suffix}",
                        raw_value=metric_sum,
                        explanation=f"Cumulative sum of '{col_clean}' across filtered records.",
                        calculation_method=f"SUM({selected_metric}) = {metric_sum:,.2f}",
                        delta=growth_delta_str,
                        delta_raw=growth_delta_val,
                        delta_label=delta_label,
                        icon="trending-up",
                        aggregation_type="SUM"
                    ))

                # Metric Average KPI
                kpis.append(KPICard(
                    title=f"Avg {col_clean}",
                    value=f"{prefix}{format_number(metric_mean)}{suffix}",
                    raw_value=metric_mean,
                    explanation=f"Mean across {len(s_metric):,} records. Median: {prefix}{format_number(metric_median)}{suffix}.",
                    calculation_method=f"MEAN({selected_metric}) = {metric_sum:,.2f} / {len(s_metric):,}",
                    delta=growth_delta_str if not is_additive else None,
                    delta_raw=growth_delta_val if not is_additive else None,
                    delta_label=delta_label if not is_additive else None,
                    icon="bar-chart-2",
                    aggregation_type="AVG"
                ))

                # If non-additive, provide Median KPI instead of Total
                if not is_additive:
                    kpis.append(KPICard(
                        title=f"Median {col_clean}",
                        value=f"{prefix}{format_number(metric_median)}{suffix}",
                        raw_value=metric_median,
                        explanation=f"50th percentile (median) of '{col_clean}'.",
                        calculation_method=f"MEDIAN({selected_metric}) = {metric_median:,.2f}",
                        icon="activity",
                        aggregation_type="MEDIAN"
                    ))

        # 5. Top Performing Category or Most Common Category
        if usable_categorical:
            cat_col = usable_categorical[0]
            if selected_metric:
                is_additive = cls.is_additive_metric(selected_metric)
                agg_type = "sum" if is_additive else "mean"
                grouped = df.groupby(cat_col, observed=True)[selected_metric].agg(agg_type).sort_values(ascending=False)

                if not grouped.empty and len(grouped) > 1:
                    top_cat = str(grouped.index[0])
                    top_cat_val = float(grouped.iloc[0])
                    prefix, suffix = cls.get_unit_formatting(selected_metric)

                    kpis.append(KPICard(
                        title=f"Top {clean_column_name(cat_col)}",
                        value=top_cat,
                        raw_value=top_cat_val,
                        explanation=f"Leading segment with {'total' if is_additive else 'average'} {clean_column_name(selected_metric)} of {prefix}{format_number(top_cat_val)}{suffix}.",
                        calculation_method=f"MAX(GROUP_BY({cat_col}, {agg_type.upper()}({selected_metric})))",
                        icon="award",
                        aggregation_type="MAX"
                    ))
            else:
                # Categorical-only: display most common category
                val_counts = df[cat_col].value_counts()
                if not val_counts.empty:
                    top_val = str(val_counts.index[0])
                    freq = int(val_counts.iloc[0])
                    pct = (freq / row_count * 100.0) if row_count > 0 else 0
                    kpis.append(KPICard(
                        title=f"Most Common {clean_column_name(cat_col)}",
                        value=top_val,
                        raw_value=freq,
                        explanation=f"Occurs {freq:,} times ({pct:.1f}% of records).",
                        calculation_method=f"MODE({cat_col}) = '{top_val}' ({freq:,}/{row_count:,})",
                        icon="tag",
                        aggregation_type="MODE"
                    ))

        # Limit to 6 cards maximum for clean, uncluttered layout
        return kpis[:6]
