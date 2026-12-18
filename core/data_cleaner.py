"""
Data profiling, quality assessment, and reversible transformation engine.
Detects missing data, duplicates, outliers, constant columns, and inconsistent labels.
Provides previewable, non-destructive cleaning transformations.
"""
from typing import Dict, List, Any, Tuple, Optional, Union
import copy
import pandas as pd
import numpy as np
from scipy import stats

from config.settings import settings
from utils.logging_config import get_logger

logger = get_logger("data_cleaner")


class DataQualityReport:
    """Encapsulates dataset quality metrics, anomalies, and recommendations."""

    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.row_count = len(df)
        self.col_count = len(df.columns)
        self.quality_score = 100.0
        self.issues: List[Dict[str, Any]] = []
        self.recommendations: List[Dict[str, Any]] = []
        self.missing_summary: Dict[str, Any] = {}
        self.duplicate_summary: Dict[str, Any] = {}
        self.constant_columns: List[str] = []
        self.high_cardinality_columns: List[Dict[str, Any]] = []
        self.outlier_summary: Dict[str, Any] = {}
        self.category_inconsistencies: Dict[str, Any] = {}
        self._analyze()

    def _analyze(self):
        """Run all quality checks and calculate holistic score."""
        self._check_missing()
        self._check_duplicates()
        self._check_constants()
        self._check_cardinality()
        self._check_outliers()
        self._check_category_inconsistencies()
        self._compute_score()
        self._generate_recommendations()

    def _check_missing(self):
        total_cells = self.row_count * self.col_count
        if total_cells == 0:
            return

        missing_per_col = self.df.isna().sum()
        cols_with_missing = missing_per_col[missing_per_col > 0]

        total_missing = int(missing_per_col.sum())
        missing_pct = (total_missing / total_cells) * 100.0

        details = []
        for col, count in cols_with_missing.items():
            pct = (count / self.row_count) * 100.0
            severity = "high" if pct > 30 else ("medium" if pct > 10 else "low")
            details.append({
                "column": str(col),
                "missing_count": int(count),
                "missing_percentage": round(pct, 2),
                "severity": severity
            })

        self.missing_summary = {
            "total_missing_cells": total_missing,
            "overall_missing_pct": round(missing_pct, 2),
            "columns_affected_count": len(cols_with_missing),
            "columns": details
        }

        if total_missing > 0:
            self.issues.append({
                "type": "missing_values",
                "severity": "high" if missing_pct > 15 else "medium",
                "title": f"{total_missing:,} Missing Values Detected ({missing_pct:.1f}% of cells)",
                "details": f"{len(cols_with_missing)} columns have missing data."
            })

    def _check_duplicates(self):
        if self.row_count == 0:
            return
        exact_dupes = int(self.df.duplicated().sum())
        dupe_pct = (exact_dupes / self.row_count) * 100.0 if self.row_count > 0 else 0.0

        self.duplicate_summary = {
            "duplicate_rows_count": exact_dupes,
            "duplicate_rows_pct": round(dupe_pct, 2)
        }

        if exact_dupes > 0:
            self.issues.append({
                "type": "duplicate_rows",
                "severity": "medium" if dupe_pct < 10 else "high",
                "title": f"{exact_dupes:,} Duplicate Rows Detected ({dupe_pct:.1f}%)",
                "details": "Identical rows detected across all columns."
            })

    def _check_constants(self):
        for col in self.df.columns:
            # Check if column has only 1 unique value
            unique_count = self.df[col].nunique(dropna=False)
            if unique_count <= 1 and self.row_count > 1:
                self.constant_columns.append(str(col))

        if self.constant_columns:
            self.issues.append({
                "type": "constant_columns",
                "severity": "low",
                "title": f"{len(self.constant_columns)} Constant Column(s) Detected",
                "details": f"Columns with zero variance: {', '.join(self.constant_columns)}"
            })

    def _check_cardinality(self):
        if self.row_count == 0:
            return
        for col in self.df.columns:
            s = self.df[col]
            if pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s):
                n_unique = s.nunique(dropna=True)
                ratio = n_unique / self.row_count
                if n_unique > settings.HIGH_CARDINALITY_MAX_COUNT and ratio > settings.HIGH_CARDINALITY_RATIO:
                    self.high_cardinality_columns.append({
                        "column": str(col),
                        "unique_count": n_unique,
                        "ratio": round(ratio, 2)
                    })

    def _check_outliers(self):
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns
        outliers_by_col = {}

        for col in numeric_cols:
            s = self.df[col].dropna()
            if len(s) < 10:
                continue

            q25 = float(s.quantile(0.25))
            q75 = float(s.quantile(0.75))
            iqr = q75 - q25

            if iqr <= 0:
                std_val = float(s.std())
                if std_val > 0:
                    mean_val = float(s.mean())
                    lower_bound = mean_val - (settings.OUTLIER_ZSCORE_THRESHOLD * std_val)
                    upper_bound = mean_val + (settings.OUTLIER_ZSCORE_THRESHOLD * std_val)
                else:
                    continue
            else:
                lower_bound = q25 - (settings.OUTLIER_IQR_MULTIPLIER * iqr)
                upper_bound = q75 + (settings.OUTLIER_IQR_MULTIPLIER * iqr)

            outlier_mask = (s < lower_bound) | (s > upper_bound)
            outlier_count = int(outlier_mask.sum())
            outlier_pct = (outlier_count / len(s)) * 100.0

            if outlier_count > 0:
                outliers_by_col[str(col)] = {
                    "count": outlier_count,
                    "percentage": round(outlier_pct, 2),
                    "lower_bound": round(lower_bound, 3),
                    "upper_bound": round(upper_bound, 3),
                    "q25": round(q25, 3),
                    "q75": round(q75, 3),
                    "min_val": round(float(s.min()), 3),
                    "max_val": round(float(s.max()), 3)
                }

        self.outlier_summary = outliers_by_col
        total_outliers = sum(v["count"] for v in outliers_by_col.values())
        if outliers_by_col:
            self.issues.append({
                "type": "outliers",
                "severity": "medium" if total_outliers > 50 else "low",
                "title": f"Statistical Outliers in {len(outliers_by_col)} Column(s)",
                "details": f"Detected values exceeding 1.5x IQR in {', '.join(list(outliers_by_col.keys())[:3])}"
            })

    def _check_category_inconsistencies(self):
        """Check for whitespace, casing, or spelling variations in categorical columns."""
        str_cols = self.df.select_dtypes(include=["object", "string"]).columns
        inconsistent = {}

        for col in str_cols:
            s = self.df[col].dropna().astype(str)
            if len(s) == 0:
                continue

            raw_unique = set(s.unique())
            # Cleaned: stripped and lowercased
            cleaned_map = {}
            for val in raw_unique:
                norm = val.strip().lower()
                if norm not in cleaned_map:
                    cleaned_map[norm] = []
                cleaned_map[norm].append(val)

            # Groups with >1 distinct representation
            variations = [vals for norm, vals in cleaned_map.items() if len(vals) > 1]
            if variations:
                inconsistent[str(col)] = {
                    "inconsistent_groups_count": len(variations),
                    "examples": variations[:3]
                }

        self.category_inconsistencies = inconsistent
        if inconsistent:
            self.issues.append({
                "type": "inconsistent_categories",
                "severity": "low",
                "title": f"Inconsistent Text Labels in {len(inconsistent)} Column(s)",
                "details": "Discrepancies found caused by differing casing or whitespace."
            })

    def _compute_score(self):
        """Calculate score from 0-100 with transparent weighted penalties."""
        score = 100.0

        # Missing values penalty (up to -35 points)
        missing_pct = self.missing_summary.get("overall_missing_pct", 0.0)
        score -= min(35.0, missing_pct * 1.2)

        # Duplicate rows penalty (up to -20 points)
        dupe_pct = self.duplicate_summary.get("duplicate_rows_pct", 0.0)
        score -= min(20.0, dupe_pct * 1.5)

        # Constant columns penalty (-5 points per constant column up to -15)
        score -= min(15.0, len(self.constant_columns) * 5.0)

        # Inconsistent categories (-5 points per column up to -10)
        score -= min(10.0, len(self.category_inconsistencies) * 3.0)

        # Extreme outliers (-5 points if high % outliers)
        outlier_cols_high = [c for c, v in self.outlier_summary.items() if v["percentage"] > 10.0]
        score -= min(10.0, len(outlier_cols_high) * 2.5)

        self.quality_score = max(5.0, min(100.0, round(score, 1)))

    def _generate_recommendations(self):
        recs = []
        if self.duplicate_summary.get("duplicate_rows_count", 0) > 0:
            recs.append({
                "action": "remove_duplicates",
                "label": "Remove Duplicate Rows",
                "priority": "High",
                "impact": f"Eliminates {self.duplicate_summary['duplicate_rows_count']} exact duplicate row(s)."
            })

        for col, count in [(c["column"], c["missing_count"]) for c in self.missing_summary.get("columns", [])]:
            pct = (count / self.row_count) * 100.0
            if pct > 60:
                recs.append({
                    "action": f"drop_column_{col}",
                    "label": f"Drop High-Missing Column '{col}'",
                    "priority": "Medium",
                    "impact": f"Column has {pct:.1f}% missing values."
                })
            else:
                recs.append({
                    "action": f"impute_{col}",
                    "label": f"Impute Missing Values in '{col}'",
                    "priority": "Medium",
                    "impact": f"Fills {count:,} empty cells using median/mode."
                })

        if self.constant_columns:
            recs.append({
                "action": "drop_constants",
                "label": "Drop Constant Columns",
                "priority": "Low",
                "impact": f"Removes {len(self.constant_columns)} column(s) with zero variance."
            })

        if self.category_inconsistencies:
            for col in self.category_inconsistencies.keys():
                recs.append({
                    "action": f"standardize_{col}",
                    "label": f"Standardize Categories in '{col}'",
                    "priority": "Low",
                    "impact": "Trims whitespace and normalizes text casing."
                })

        self.recommendations = recs

    def to_dict(self) -> Dict[str, Any]:
        return {
            "quality_score": self.quality_score,
            "row_count": self.row_count,
            "col_count": self.col_count,
            "issues": self.issues,
            "recommendations": self.recommendations,
            "missing_summary": self.missing_summary,
            "duplicate_summary": self.duplicate_summary,
            "constant_columns": self.constant_columns,
            "high_cardinality_columns": self.high_cardinality_columns,
            "outlier_summary": self.outlier_summary,
            "category_inconsistencies": self.category_inconsistencies
        }


class DataCleaner:
    """Safe, reversible data transformation engine."""

    @staticmethod
    def remove_duplicates(df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
        """Remove exact duplicate rows. Returns (cleaned_df, rows_removed)."""
        initial_len = len(df)
        cleaned = df.drop_duplicates().copy()
        removed = initial_len - len(cleaned)
        return cleaned, removed

    @staticmethod
    def drop_constant_columns(df: pd.DataFrame, columns: Optional[List[str]] = None) -> Tuple[pd.DataFrame, List[str]]:
        """Drop columns with single unique value."""
        if columns is None:
            columns = [c for c in df.columns if df[c].nunique(dropna=False) <= 1 and len(df) > 1]
        existing_to_drop = [c for c in columns if c in df.columns]
        cleaned = df.drop(columns=existing_to_drop).copy()
        return cleaned, existing_to_drop

    @staticmethod
    def fill_missing(
        df: pd.DataFrame,
        column: str,
        strategy: str = "median",
        constant_value: Any = None
    ) -> Tuple[pd.DataFrame, int]:
        """
        Fill missing values in a column.
        Strategies: 'mean', 'median', 'mode', 'forward_fill', 'constant', 'drop_rows'
        """
        if column not in df.columns:
            return df.copy(), 0

        cleaned = df.copy()
        missing_count = int(cleaned[column].isna().sum())
        if missing_count == 0:
            return cleaned, 0

        if strategy == "drop_rows":
            cleaned = cleaned.dropna(subset=[column]).copy()
            return cleaned, missing_count

        s = cleaned[column]
        if strategy == "mean" and pd.api.types.is_numeric_dtype(s):
            val = s.mean()
            cleaned[column] = s.fillna(val)
        elif strategy == "median" and pd.api.types.is_numeric_dtype(s):
            val = s.median()
            cleaned[column] = s.fillna(val)
        elif strategy == "mode":
            mode_vals = s.mode()
            val = mode_vals.iloc[0] if len(mode_vals) > 0 else "Unknown"
            cleaned[column] = s.fillna(val)
        elif strategy == "forward_fill":
            cleaned[column] = s.ffill().bfill()
        elif strategy == "constant":
            val = constant_value if constant_value is not None else ("Unknown" if pd.api.types.is_object_dtype(s) else 0)
            cleaned[column] = s.fillna(val)

        return cleaned, missing_count

    @staticmethod
    def handle_outliers(
        df: pd.DataFrame,
        column: str,
        action: str = "cap",
        multiplier: float = 1.5
    ) -> Tuple[pd.DataFrame, int]:
        """
        Cap (winsorize) or remove outliers in numeric column based on IQR.
        action: 'cap' or 'remove'
        """
        if column not in df.columns or not pd.api.types.is_numeric_dtype(df[column]):
            return df.copy(), 0

        cleaned = df.copy()
        s = cleaned[column].dropna()
        if len(s) < 10:
            return cleaned, 0

        q25 = s.quantile(0.25)
        q75 = s.quantile(0.75)
        iqr = q75 - q25
        if iqr <= 0:
            std_val = float(s.std())
            if std_val > 0:
                mean_val = float(s.mean())
                lower_bound = mean_val - (settings.OUTLIER_ZSCORE_THRESHOLD * std_val)
                upper_bound = mean_val + (settings.OUTLIER_ZSCORE_THRESHOLD * std_val)
            else:
                return cleaned, 0
        else:
            lower_bound = q25 - (multiplier * iqr)
            upper_bound = q75 + (multiplier * iqr)

        mask = (cleaned[column] < lower_bound) | (cleaned[column] > upper_bound)
        affected = int(mask.sum())

        if action == "cap":
            cleaned[column] = cleaned[column].clip(lower=lower_bound, upper=upper_bound)
        elif action == "remove":
            cleaned = cleaned[~mask].copy()

        return cleaned, affected

    @staticmethod
    def standardize_categories(
        df: pd.DataFrame,
        column: str,
        case: str = "title"
    ) -> Tuple[pd.DataFrame, int]:
        """Trim whitespace and standardize casing in categorical/text column."""
        if column not in df.columns or not (pd.api.types.is_object_dtype(df[column]) or pd.api.types.is_string_dtype(df[column])):
            return df.copy(), 0

        cleaned = df.copy()
        s = cleaned[column].astype(str)
        if case == "title":
            trans = s.str.strip().str.title()
        elif case == "lower":
            trans = s.str.strip().str.lower()
        elif case == "upper":
            trans = s.str.strip().str.upper()
        else:
            trans = s.str.strip()

        # Handle previously null values that turned into "Nan" / "None"
        mask_original_na = df[column].isna()
        trans[mask_original_na] = np.nan

        diff_count = int((s != trans).sum())
        cleaned[column] = trans
        return cleaned, diff_count

    @staticmethod
    def convert_column_type(
        df: pd.DataFrame,
        column: str,
        target_type: str
    ) -> Tuple[pd.DataFrame, bool, str]:
        """Safely cast column to numeric, datetime, string, or category."""
        if column not in df.columns:
            return df.copy(), False, "Column not found."

        cleaned = df.copy()
        try:
            if target_type == "numeric":
                cleaned[column] = pd.to_numeric(cleaned[column], errors='coerce')
            elif target_type == "datetime":
                cleaned[column] = pd.to_datetime(cleaned[column], errors='coerce')
            elif target_type == "string":
                cleaned[column] = cleaned[column].astype(str)
            elif target_type == "category":
                cleaned[column] = cleaned[column].astype("category")
            else:
                return df.copy(), False, f"Unknown target type: {target_type}"
            return cleaned, True, f"Successfully converted '{column}' to {target_type}."
        except Exception as e:
            return df.copy(), False, f"Type conversion failed: {str(e)}"
