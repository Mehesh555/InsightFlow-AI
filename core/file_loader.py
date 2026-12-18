"""
File loading and initial structural extraction module.
Handles CSV, XLSX, XLS formats, multi-sheet selection, encoding detection,
duplicate column disambiguation, and intelligent type inference.
"""
import io
from pathlib import Path
from typing import Tuple, List, Dict, Any, Optional, Union
import pandas as pd
import numpy as np
import openpyxl

from config.settings import settings
from utils.formatting import format_bytes
from utils.logging_config import get_logger
from core.validators import validate_file_metadata, validate_dataframe, ValidationError, classify_column_role, is_identifier_column

logger = get_logger("file_loader")


class FileLoader:
    """Robust, memory-aware file loader for tabular datasets."""

    ENCODINGS_TO_TRY = ["utf-8", "utf-8-sig", "latin1", "cp1252", "iso-8859-1"]

    @classmethod
    def get_excel_sheets(cls, file_content: Union[bytes, io.BytesIO], filename: str) -> List[str]:
        """Inspect Excel workbook and return list of sheet names."""
        ext = Path(filename).suffix.lower()
        if ext not in [".xlsx", ".xls"]:
            return []

        bio = file_content if isinstance(file_content, io.BytesIO) else io.BytesIO(file_content)
        try:
            if ext == ".xlsx":
                wb = openpyxl.load_workbook(bio, read_only=True, keep_links=False)
                sheets = wb.sheetnames
                wb.close()
                return sheets
            else:
                # Older .xls format
                excel_file = pd.ExcelFile(bio)
                return excel_file.sheet_names
        except Exception as e:
            logger.warning(f"Could not read sheet names directly: {e}")
            try:
                bio.seek(0)
                excel_file = pd.ExcelFile(bio)
                return excel_file.sheet_names
            except Exception as e2:
                logger.error(f"Failed to inspect Excel file {filename}: {e2}")
                raise ValidationError(f"Unable to read Excel file structure: {str(e2)}")

    @classmethod
    def load_file(
        cls,
        file_input: Union[bytes, io.BytesIO, Path, str],
        filename: str,
        sheet_name: Optional[str] = None
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Load dataset into pandas DataFrame with complete metadata.
        Returns: (df, metadata_dict)
        """
        # Read bytes
        if isinstance(file_input, (str, Path)):
            with open(file_input, "rb") as f:
                content = f.read()
        elif isinstance(file_input, io.BytesIO):
            file_input.seek(0)
            content = file_input.read()
        else:
            content = file_input

        file_size = len(content)

        # Validate metadata
        valid, err = validate_file_metadata(filename, file_size)
        if not valid:
            raise ValidationError(err)

        ext = Path(filename).suffix.lower()
        df: Optional[pd.DataFrame] = None
        detected_encoding: Optional[str] = None
        duplicate_cols_found: List[str] = []

        # Load CSV
        if ext == ".csv":
            df, detected_encoding = cls._read_csv_with_fallback(content)
        # Load Excel
        elif ext in [".xlsx", ".xls"]:
            df = cls._read_excel(content, ext, sheet_name)
        else:
            raise ValidationError(f"Unsupported file extension: {ext}")

        # Check basic dataframe validity
        valid_df, df_err = validate_dataframe(df)
        if not valid_df:
            raise ValidationError(df_err)

        # Disambiguate duplicate column names if any
        df, duplicate_cols_found = cls._disambiguate_columns(df)

        # Infer and optimize datatypes safely
        df = cls._safe_type_inference(df)

        # Calculate dataset metadata
        metadata = cls._build_metadata(
            df=df,
            filename=filename,
            file_size=file_size,
            encoding=detected_encoding,
            sheet_name=sheet_name,
            duplicate_cols=duplicate_cols_found
        )

        return df, metadata

    @classmethod
    def _read_csv_with_fallback(cls, content: bytes) -> Tuple[pd.DataFrame, str]:
        """Attempt to read CSV using standard encodings and delimiters."""
        last_err = None
        for enc in cls.ENCODINGS_TO_TRY:
            try:
                bio = io.BytesIO(content)
                # Try standard comma/autodetect engine
                df = pd.read_csv(bio, encoding=enc, sep=None, engine="python")
                return df, enc
            except Exception as e:
                last_err = e
                try:
                    # Fallback to standard C engine with comma delimiter
                    bio = io.BytesIO(content)
                    df = pd.read_csv(bio, encoding=enc, sep=",")
                    return df, enc
                except Exception as e2:
                    last_err = e2
                    continue

        raise ValidationError(f"Failed to parse CSV file with any supported encoding: {last_err}")

    @classmethod
    def _read_excel(cls, content: bytes, ext: str, sheet_name: Optional[str]) -> pd.DataFrame:
        """Read Excel sheet safely."""
        bio = io.BytesIO(content)
        try:
            target_sheet = sheet_name if sheet_name else 0
            engine = "openpyxl" if ext == ".xlsx" else "xlrd"
            df = pd.read_excel(bio, sheet_name=target_sheet, engine=engine)
            return df
        except Exception as e:
            # Fallback without explicit engine
            try:
                bio.seek(0)
                df = pd.read_excel(bio, sheet_name=sheet_name if sheet_name else 0)
                return df
            except Exception as e2:
                raise ValidationError(f"Error reading Excel sheet: {str(e2)}")

    @classmethod
    def _disambiguate_columns(cls, df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
        """Detect and rename duplicate column headers with _2, _3 suffix, normalizing pandas .1, .2 suffixes."""
        import re
        cols = list(df.columns)
        seen: Dict[str, int] = {}
        new_cols: List[str] = []
        duplicates: List[str] = []

        for c in cols:
            col_str = str(c).strip() if str(c).strip() else "Unnamed"
            # Check if pandas auto-mangled as col.1, col.2
            m = re.match(r'^(.*?)\.(\d+)$', col_str)
            if m:
                base = m.group(1)
                idx = int(m.group(2)) + 1
                new_name = f"{base}_{idx}"
                new_cols.append(new_name)
                duplicates.append(base)
                seen[base] = max(seen.get(base, 1), idx)
            elif col_str in seen:
                seen[col_str] += 1
                new_name = f"{col_str}_{seen[col_str]}"
                new_cols.append(new_name)
                duplicates.append(col_str)
            else:
                seen[col_str] = 1
                new_cols.append(col_str)

        df.columns = new_cols
        return df, duplicates

    @classmethod
    def _safe_type_inference(cls, df: pd.DataFrame) -> pd.DataFrame:
        """
        Carefully inspect columns to cast numeric and datetime columns
        without corrupting textual columns or arbitrary strings.
        """
        for col in df.columns:
            series = df[col]
            # Skip if already datetime or boolean
            if pd.api.types.is_datetime64_any_dtype(series) or pd.api.types.is_bool_dtype(series):
                continue

            # If object or string dtype, check if it's numeric or date
            if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
                non_null = series.dropna()
                if len(non_null) == 0:
                    continue

                # Sample up to 100 non-null values for fast check
                sample = non_null.head(100)

                # 1. Check if numeric
                # First check if strings look like numbers or percentages or currency
                clean_sample = sample.astype(str).str.strip().str.replace(r'[\$,]', '', regex=True)
                numeric_converted = pd.to_numeric(clean_sample, errors='coerce')
                num_valid_ratio = numeric_converted.notna().sum() / len(clean_sample)

                if num_valid_ratio >= 0.95:
                    # Safely convert entire series to numeric if clean
                    cleaned_series = series.astype(str).str.strip().str.replace(r'[\$,]', '', regex=True)
                    df[col] = pd.to_numeric(cleaned_series, errors='coerce')
                    continue

                # 2. Check if datetime
                # Date strings usually have separators like - or / or : or look like ISO dates
                has_date_separators = sample.astype(str).str.contains(r'[-/:]', regex=True).mean() > 0.8
                if has_date_separators:
                    try:
                        parsed_sample = pd.to_datetime(sample, errors='coerce')
                        date_valid_ratio = parsed_sample.notna().sum() / len(sample)
                        if date_valid_ratio >= 0.85:
                            # Parse full column
                            df[col] = pd.to_datetime(series, errors='coerce')
                            continue
                    except Exception:
                        pass

        return df

    @classmethod
    def _build_metadata(
        cls,
        df: pd.DataFrame,
        filename: str,
        file_size: int,
        encoding: Optional[str],
        sheet_name: Optional[str],
        duplicate_cols: List[str]
    ) -> Dict[str, Any]:
        """Construct a comprehensive structural metadata dictionary."""
        row_count, col_count = df.shape
        mem_usage = int(df.memory_usage(deep=True).sum())
        total_cells = row_count * col_count
        total_missing = int(df.isna().sum().sum())
        missing_pct = (total_missing / total_cells * 100.0) if total_cells > 0 else 0.0

        column_details = []
        numeric_cols = []
        candidate_metrics = []
        categorical_cols = []
        high_cardinality_cols = []
        identifier_cols = []
        datetime_cols = []
        boolean_cols = []
        text_cols = []

        for col in df.columns:
            s = df[col]
            dtype_str = str(s.dtype)
            n_unique = int(s.nunique(dropna=True))
            col_missing = int(s.isna().sum())
            col_missing_pct = (col_missing / row_count * 100.0) if row_count > 0 else 0.0

            role = classify_column_role(s, str(col), row_count)

            if role == "datetime_dimension":
                datetime_cols.append(col)
            elif role == "boolean_dimension":
                boolean_cols.append(col)
            elif role == "identifier":
                identifier_cols.append(col)
            elif role in ("numeric_measure", "numeric_discrete"):
                numeric_cols.append(col)
                if role == "numeric_measure":
                    candidate_metrics.append(col)
            elif role == "categorical_dimension":
                categorical_cols.append(col)
            elif role == "categorical_high_cardinality":
                high_cardinality_cols.append(col)
            else:
                text_cols.append(col)

            # Format sample values cleanly as string list to avoid heterogeneous Arrow serialization errors
            sample_list = [str(x) for x in s.dropna().head(3).tolist()]

            column_details.append({
                "name": str(col),
                "dtype": dtype_str,
                "role": role,
                "unique_count": n_unique,
                "missing_count": col_missing,
                "missing_pct": round(col_missing_pct, 2),
                "sample_values": sample_list
            })

        return {
            "filename": filename,
            "file_size_bytes": file_size,
            "file_size_formatted": format_bytes(file_size),
            "sheet_name": sheet_name,
            "encoding": encoding,
            "row_count": row_count,
            "col_count": col_count,
            "memory_usage_bytes": mem_usage,
            "memory_usage_formatted": format_bytes(mem_usage),
            "total_missing_values": total_missing,
            "missing_percentage": round(missing_pct, 2),
            "duplicate_columns_fixed": duplicate_cols,
            "columns": column_details,
            "column_types": {
                "numeric": candidate_metrics if candidate_metrics else numeric_cols,
                "all_numeric": numeric_cols,
                "categorical": categorical_cols,
                "high_cardinality": high_cardinality_cols,
                "identifiers": identifier_cols,
                "datetime": datetime_cols,
                "boolean": boolean_cols,
                "text": text_cols
            }
        }
