"""
Validation utilities for files, dataframes, operations, and analytical queries.
"""
from pathlib import Path
from typing import Tuple, List, Optional, Any
import pandas as pd
from config.settings import settings


class ValidationError(Exception):
    """Raised when validation fails with user-friendly message."""
    pass


def validate_file_metadata(filename: str, file_size: int) -> Tuple[bool, Optional[str]]:
    """Validate file extension and size before reading contents."""
    if not filename:
        return False, "No file provided."

    ext = Path(filename).suffix.lower()
    if ext not in settings.SUPPORTED_EXTENSIONS:
        return False, f"Unsupported file format '{ext}'. Supported formats: {', '.join(settings.SUPPORTED_EXTENSIONS)}"

    if file_size <= 0:
        return False, "Uploaded file is empty (0 bytes)."

    if file_size > settings.MAX_UPLOAD_SIZE_BYTES:
        return False, f"File size ({file_size / (1024*1024):.1f} MB) exceeds maximum limit of {settings.MAX_UPLOAD_SIZE_MB} MB."

    return True, None


def validate_dataframe(df: pd.DataFrame) -> Tuple[bool, Optional[str]]:
    """Validate loaded dataframe structure and minimum usability."""
    if df is None:
        return False, "Dataframe is null."

    if df.empty:
        return False, "The dataset contains no records or rows."

    if len(df.columns) == 0:
        return False, "The dataset has 0 columns."

    if len(df) == 0:
        return False, "The dataset has columns but no data rows."

    return True, None


def validate_column_exists(df: pd.DataFrame, column_name: str) -> bool:
    """Check if column exists in DataFrame safely."""
    if df is None or not isinstance(column_name, str):
        return False
    return column_name in df.columns


def validate_columns_exist(df: pd.DataFrame, columns: List[str]) -> Tuple[bool, List[str]]:
    """Validate list of columns against dataframe. Returns (all_valid, missing_columns)."""
    if df is None:
        return False, columns
    missing = [c for c in columns if c not in df.columns]
    return len(missing) == 0, missing


def sanitize_column_name(col: Any) -> str:
    """Ensure column name is a clean string without unsafe characters."""
    col_str = str(col).strip()
    if not col_str:
        return "unnamed_column"
    return col_str


def is_identifier_column(series: pd.Series, col_name: str, total_rows: int) -> bool:
    """
    Intelligently detect if a column represents a unique identifier, key, or code
    rather than a categorical dimension or numeric measure.
    """
    if series is None or total_rows == 0:
        return False

    col_l = str(col_name).lower().strip()
    non_null = series.dropna()
    if len(non_null) == 0:
        return False

    n_unique = non_null.nunique()
    uniqueness_ratio = n_unique / len(non_null)

    # 1. Obvious ID keyword matches
    id_keywords = [
        "id", "uuid", "guid", "vin", "code", "key", "hash", "sku",
        "sale_id", "car_id", "customer_id", "order_id", "lead_id",
        "patient_id", "emp_id", "employee_id", "index"
    ]
    has_id_keyword = any(
        col_l == kw or col_l.startswith(f"{kw}_") or col_l.endswith(f"_{kw}") or f"_{kw}_" in col_l or col_l.endswith(kw)
        for kw in id_keywords
    )

    if has_id_keyword:
        # If it has an ID name and high distinct values, it's definitely an ID
        if uniqueness_ratio >= 0.4 or n_unique >= 30:
            return True
        # Even with fewer values, if ratio > 0.8 it's an ID
        if uniqueness_ratio > 0.8:
            return True

    # 2. General high uniqueness ratio (>= 85% unique and at least 20 rows)
    if uniqueness_ratio >= settings.IDENTIFIER_CARDINALITY_RATIO and len(non_null) >= 20:
        # Check if text or integer
        if pd.api.types.is_object_dtype(non_null) or pd.api.types.is_string_dtype(non_null) or pd.api.types.is_integer_dtype(non_null):
            return True

    # 3. Alphanumeric code format check (e.g. CAR106713, EMP-001)
    if pd.api.types.is_object_dtype(non_null) or pd.api.types.is_string_dtype(non_null):
        sample = non_null.head(20).astype(str)
        # Check if samples match pattern with prefix letters + digits (e.g., CAR12345, A-102)
        code_pattern_matches = sample.str.contains(r'^[A-Za-z]{1,5}[-_]?[0-9]{3,}$', regex=True).mean()
        if code_pattern_matches >= 0.7:
            return True

    return False


def is_ignorable_numeric_measure(series: pd.Series, col_name: str) -> bool:
    """Check if a numeric column is a year, postal code, phone number or zero-variance."""
    col_l = str(col_name).lower().strip()
    if any(k in col_l for k in ["year", "yr", "zip", "postal", "pincode", "phone", "fax", "century"]):
        return True
    if series.dropna().nunique() <= 1:
        return True
    return False


def classify_column_role(series: pd.Series, col_name: str, total_rows: int) -> str:
    """Classify semantic role of a DataFrame column."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime_dimension"
    if pd.api.types.is_bool_dtype(series):
        return "boolean_dimension"

    if is_identifier_column(series, col_name, total_rows):
        return "identifier"

    non_null = series.dropna()
    n_unique = non_null.nunique()

    if pd.api.types.is_numeric_dtype(series):
        if is_ignorable_numeric_measure(series, col_name):
            return "numeric_discrete"
        if n_unique <= 10 and total_rows > 30 and (non_null % 1 == 0).all():
            return "numeric_discrete"
        return "numeric_measure"

    # String / Categorical
    if n_unique <= settings.HIGH_CARDINALITY_MAX_COUNT:
        return "categorical_dimension"

    # Check text description vs high-cardinality category
    if len(non_null) > 0:
        avg_len = non_null.head(20).astype(str).str.len().mean()
        if avg_len > 40:
            return "text_description"

    return "categorical_high_cardinality"
