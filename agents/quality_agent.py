"""
Quality Agent.
Inspects data health, identifies anomalies, and provides automated recommendations.
"""
from typing import Dict, Any, List, Tuple
import pandas as pd
from core.data_cleaner import DataQualityReport, DataCleaner
from utils.logging_config import get_logger

logger = get_logger("quality_agent")


class QualityAgent:
    """Agent responsible for dataset hygiene, quality scoring, and remediation."""

    def __init__(self, df: pd.DataFrame):
        self.df = df

    def run(self) -> Dict[str, Any]:
        """Generate comprehensive quality assessment."""
        logger.info("Executing Data Quality evaluation")
        report = DataQualityReport(self.df)
        return report.to_dict()

    @staticmethod
    def preview_clean_action(
        df: pd.DataFrame,
        action: str,
        params: Dict[str, Any]
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Execute a proposed cleaning action in preview mode without committing.
        Returns: (transformed_df, impact_summary)
        """
        initial_rows = len(df)
        initial_missing = int(df.isna().sum().sum())

        cleaned_df = df.copy()
        affected_count = 0
        details = ""

        if action == "remove_duplicates":
            cleaned_df, affected_count = DataCleaner.remove_duplicates(df)
            details = f"Removed {affected_count} duplicate row(s)."

        elif action == "drop_constants":
            cleaned_df, dropped = DataCleaner.drop_constant_columns(df)
            affected_count = len(dropped)
            details = f"Dropped {affected_count} constant column(s): {', '.join(dropped)}"

        elif action == "fill_missing":
            col = params.get("column")
            strategy = params.get("strategy", "median")
            cleaned_df, affected_count = DataCleaner.fill_missing(df, col, strategy=strategy)
            details = f"Filled {affected_count} missing value(s) in '{col}' using {strategy}."

        elif action == "handle_outliers":
            col = params.get("column")
            opt = params.get("action", "cap")
            cleaned_df, affected_count = DataCleaner.handle_outliers(df, col, action=opt)
            details = f"{'Capped' if opt == 'cap' else 'Removed'} {affected_count} outlier value(s) in '{col}'."

        elif action == "standardize_categories":
            col = params.get("column")
            case = params.get("case", "title")
            cleaned_df, affected_count = DataCleaner.standardize_categories(df, col, case=case)
            details = f"Standardized {affected_count} text record(s) in '{col}' to {case} case."

        elif action == "convert_type":
            col = params.get("column")
            target_type = params.get("target_type", "numeric")
            cleaned_df, success, details = DataCleaner.convert_column_type(df, col, target_type)
            affected_count = 1 if success else 0

        final_rows = len(cleaned_df)
        final_missing = int(cleaned_df.isna().sum().sum())

        impact = {
            "action": action,
            "details": details,
            "initial_rows": initial_rows,
            "final_rows": final_rows,
            "row_delta": final_rows - initial_rows,
            "initial_missing": initial_missing,
            "final_missing": final_missing,
            "missing_reduced": initial_missing - final_missing,
            "affected_count": affected_count
        }

        return cleaned_df, impact
