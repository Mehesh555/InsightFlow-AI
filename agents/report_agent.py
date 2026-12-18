"""
Report Agent.
Compiles executive summaries, quality profiles, KPIs, and statistical findings
into downloadable PDF documents, structured Excel workbooks, and CSV extracts.
"""
from typing import Dict, List, Any
import pandas as pd
from core.export_manager import ExportManager
from utils.logging_config import get_logger

logger = get_logger("report_agent")


class ReportAgent:
    """Agent orchestrating report exports."""

    def __init__(
        self,
        df: pd.DataFrame,
        metadata: Dict[str, Any],
        quality: Dict[str, Any],
        kpis: List[Dict[str, Any]],
        insights: Dict[str, Any],
        stats_df: pd.DataFrame
    ):
        self.df = df
        self.metadata = metadata
        self.quality = quality
        self.kpis = kpis
        self.insights = insights
        self.stats_df = stats_df

    def build_pdf_report(self) -> bytes:
        """Generate PDF report bytes."""
        logger.info("ReportAgent generating executive PDF report")
        exec_summary = self.insights.get("executive_summary", "No executive summary available.")
        key_findings = self.insights.get("key_findings", [])
        return ExportManager.generate_pdf_report(
            df=self.df,
            metadata=self.metadata,
            quality_report=self.quality,
            kpis=self.kpis,
            executive_summary=exec_summary,
            insights=key_findings
        )

    def build_excel_workbook(self) -> bytes:
        """Generate multi-sheet Excel workbook bytes."""
        logger.info("ReportAgent generating multi-sheet Excel workbook")
        return ExportManager.generate_excel_workbook(
            df=self.df,
            metadata=self.metadata,
            quality_report=self.quality,
            kpis=self.kpis,
            stats_df=self.stats_df
        )

    def build_csv_extract(self) -> bytes:
        """Generate CSV export bytes."""
        return ExportManager.generate_csv_bytes(self.df)
