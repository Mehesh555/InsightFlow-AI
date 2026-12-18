"""
Formatting utilities for numbers, currencies, percentages, and data display.
"""
from typing import Union, Optional
import math
import re


def format_bytes(size_bytes: Union[int, float]) -> str:
    """Format byte size into human readable string (KB, MB, GB)."""
    if size_bytes is None or math.isnan(size_bytes) or size_bytes < 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    unit_index = 0
    val = float(size_bytes)
    while val >= 1024.0 and unit_index < len(units) - 1:
        val /= 1024.0
        unit_index += 1
    if unit_index == 0:
        return f"{int(val)} {units[unit_index]}"
    return f"{val:.1f} {units[unit_index]}"


def format_number(val: Union[int, float, None], prefix: str = "", suffix: str = "", decimals: int = 2) -> str:
    """Format numeric values into compact, readable strings (e.g. 1.2M, 45.3K, $100.50)."""
    if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
        return "N/A"

    try:
        abs_val = abs(val)
        sign = "-" if val < 0 else ""

        if abs_val >= 1_000_000_000:
            formatted = f"{abs_val / 1_000_000_000:.{decimals}f}B"
        elif abs_val >= 1_000_000:
            formatted = f"{abs_val / 1_000_000:.{decimals}f}M"
        elif abs_val >= 10_000:
            formatted = f"{abs_val / 1_000:.1f}K"
        elif abs_val >= 100:
            formatted = f"{abs_val:,.{decimals}f}".rstrip("0").rstrip(".")
        elif abs_val >= 1:
            formatted = f"{abs_val:.{decimals}f}".rstrip("0").rstrip(".")
        elif abs_val > 0:
            formatted = f"{abs_val:.4f}".rstrip("0").rstrip(".")
        else:
            formatted = "0"

        return f"{sign}{prefix}{formatted}{suffix}"
    except Exception:
        return str(val)


def format_percentage(val: Union[int, float, None], decimals: int = 1, is_ratio: bool = True) -> str:
    """Format percentage value. If is_ratio is True, 0.15 becomes 15.0%."""
    if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
        return "N/A"
    try:
        factor = 100.0 if is_ratio else 1.0
        pct = float(val) * factor
        return f"{pct:.{decimals}f}%"
    except Exception:
        return "N/A"


def format_delta(delta: Union[int, float, None], is_ratio: bool = True, decimals: int = 1) -> str:
    """Format delta with +/- sign and arrow."""
    if delta is None or (isinstance(delta, float) and (math.isnan(delta) or math.isinf(delta))):
        return "N/A"
    try:
        factor = 100.0 if is_ratio else 1.0
        val = float(delta) * factor
        sign = "+" if val > 0 else ""
        return f"{sign}{val:.{decimals}f}%"
    except Exception:
        return "N/A"


def clean_column_name(col: str) -> str:
    """Clean and standardize column name for display and queries."""
    if not isinstance(col, str):
        col = str(col)
    clean = re.sub(r'[\s_]+', ' ', col).strip()
    return clean.title() if clean.islower() else clean


def truncate_string(text: str, max_length: int = 50) -> str:
    """Truncate text with ellipsis if exceeding max length."""
    if not text:
        return ""
    text_str = str(text)
    if len(text_str) <= max_length:
        return text_str
    return text_str[:max_length - 3] + "..."
