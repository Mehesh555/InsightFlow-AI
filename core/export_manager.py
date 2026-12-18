"""
Export and reporting manager.
Generates multi-sheet Excel workbooks, executive PDF reports (using ReportLab),
and filtered CSV files for download.
"""
import io
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from config.settings import settings
from utils.formatting import clean_column_name, format_number
from utils.logging_config import get_logger

logger = get_logger("export_manager")


class ExportManager:
    """Handles generation of PDF, Excel, and CSV export packages."""

    @classmethod
    def generate_csv_bytes(cls, df: pd.DataFrame) -> bytes:
        """Export dataframe to CSV bytes."""
        return df.to_csv(index=False).encode("utf-8")

    @classmethod
    def generate_excel_workbook(
        cls,
        df: pd.DataFrame,
        metadata: Dict[str, Any],
        quality_report: Dict[str, Any],
        kpis: List[Dict[str, Any]],
        stats_df: pd.DataFrame
    ) -> bytes:
        """
        Generate a multi-sheet formatted Excel workbook containing:
        1. Executive Summary & KPIs
        2. Data Quality & Column Schema
        3. Descriptive Statistics
        4. Active Data Records
        """
        wb = openpyxl.Workbook()
        # Remove default sheet
        wb.remove(wb.active)

        # Style definitions
        header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
        sub_fill = PatternFill(start_color="3B82F6", end_color="3B82F6", fill_type="solid")
        card_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        title_font = Font(name="Calibri", size=16, bold=True, color="1E3A8A")
        bold_font = Font(name="Calibri", size=11, bold=True)
        thin_border = Border(
            left=Side(style='thin', color='E2E8F0'),
            right=Side(style='thin', color='E2E8F0'),
            top=Side(style='thin', color='E2E8F0'),
            bottom=Side(style='thin', color='E2E8F0')
        )

        # ----------------- SHEET 1: Executive Summary -----------------
        ws_exec = wb.create_sheet(title="Executive Summary")
        ws_exec.views.sheetView[0].showGridLines = True

        ws_exec.cell(row=2, column=2, value="InsightFlow AI — Executive Summary Report").font = title_font
        ws_exec.cell(row=3, column=2, value=f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}").font = Font(italic=True, color="64748B")

        # Metadata Table
        meta_rows = [
            ("Dataset Name", metadata.get("filename", "Active Dataset")),
            ("Total Rows", f"{metadata.get('row_count', len(df)):,}"),
            ("Total Columns", f"{metadata.get('col_count', len(df.columns)):,}"),
            ("Quality Score", f"{quality_report.get('quality_score', 100.0)} / 100"),
            ("Data Completeness", f"{100.0 - quality_report.get('missing_summary', {}).get('overall_missing_pct', 0.0):.1f}%")
        ]

        ws_exec.cell(row=5, column=2, value="Dataset Profile Overview").font = bold_font
        for r_idx, (k, v) in enumerate(meta_rows, start=6):
            c1 = ws_exec.cell(row=r_idx, column=2, value=k)
            c2 = ws_exec.cell(row=r_idx, column=3, value=v)
            c1.font = bold_font
            c1.border = thin_border
            c2.border = thin_border

        # KPIs Table
        ws_exec.cell(row=13, column=2, value="Key Performance Indicators").font = bold_font
        headers = ["KPI Metric", "Calculated Value", "Calculation Method", "Explanation"]
        for c_idx, h in enumerate(headers, start=2):
            cell = ws_exec.cell(row=14, column=c_idx, value=h)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        for r_idx, kpi in enumerate(kpis, start=15):
            ws_exec.cell(row=r_idx, column=2, value=kpi.get("title")).font = bold_font
            ws_exec.cell(row=r_idx, column=3, value=str(kpi.get("value"))).alignment = Alignment(horizontal="center")
            ws_exec.cell(row=r_idx, column=4, value=kpi.get("calculation_method"))
            ws_exec.cell(row=r_idx, column=5, value=kpi.get("explanation"))
            for c_idx in range(2, 6):
                ws_exec.cell(row=r_idx, column=c_idx).border = thin_border

        # ----------------- SHEET 2: Data Quality & Schema -----------------
        ws_dq = wb.create_sheet(title="Data Quality & Schema")
        ws_dq.views.sheetView[0].showGridLines = True
        ws_dq.cell(row=2, column=2, value="Column Schema & Quality Analysis").font = title_font

        dq_headers = ["Column Name", "Inferred Role", "Data Type", "Unique Values", "Missing Count", "Missing %", "Outlier Count"]
        for c_idx, h in enumerate(dq_headers, start=2):
            cell = ws_dq.cell(row=4, column=c_idx, value=h)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        cols_info = metadata.get("columns", [])
        outliers = quality_report.get("outlier_summary", {})

        for r_idx, col in enumerate(cols_info, start=5):
            c_name = col.get("name")
            out_cnt = outliers.get(c_name, {}).get("count", 0)
            ws_dq.cell(row=r_idx, column=2, value=c_name).font = bold_font
            ws_dq.cell(row=r_idx, column=3, value=col.get("role"))
            ws_dq.cell(row=r_idx, column=4, value=col.get("dtype"))
            ws_dq.cell(row=r_idx, column=5, value=col.get("unique_count")).alignment = Alignment(horizontal="right")
            ws_dq.cell(row=r_idx, column=6, value=col.get("missing_count")).alignment = Alignment(horizontal="right")
            ws_dq.cell(row=r_idx, column=7, value=f"{col.get('missing_pct')}%").alignment = Alignment(horizontal="right")
            ws_dq.cell(row=r_idx, column=8, value=out_cnt).alignment = Alignment(horizontal="right")
            for c_idx in range(2, 9):
                ws_dq.cell(row=r_idx, column=c_idx).border = thin_border

        # ----------------- SHEET 3: Descriptive Statistics -----------------
        ws_stats = wb.create_sheet(title="Descriptive Statistics")
        ws_stats.views.sheetView[0].showGridLines = True
        ws_stats.cell(row=2, column=2, value="Numeric Descriptive Statistics").font = title_font

        if not stats_df.empty:
            stat_headers = ["Metric"] + list(stats_df.columns)
            for c_idx, h in enumerate(stat_headers, start=2):
                cell = ws_stats.cell(row=4, column=c_idx, value=str(h))
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")

            for r_idx, (metric_name, row_series) in enumerate(stats_df.iterrows(), start=5):
                ws_stats.cell(row=r_idx, column=2, value=str(metric_name)).font = bold_font
                for c_idx, val in enumerate(row_series, start=3):
                    cell = ws_stats.cell(row=r_idx, column=c_idx, value=round(val, 2) if isinstance(val, (int, float)) else val)
                    cell.alignment = Alignment(horizontal="right")
                for c_idx in range(2, len(stat_headers) + 2):
                    ws_stats.cell(row=r_idx, column=c_idx).border = thin_border

        # ----------------- SHEET 4: Active Data Sample -----------------
        ws_data = wb.create_sheet(title="Active Data Sample")
        ws_data.views.sheetView[0].showGridLines = True
        ws_data.cell(row=2, column=2, value="Active Dataset (First 2,000 Records)").font = title_font

        sample_slice = df.head(2000)
        data_headers = list(sample_slice.columns)
        for c_idx, h in enumerate(data_headers, start=2):
            cell = ws_data.cell(row=4, column=c_idx, value=str(h))
            cell.fill = sub_fill
            cell.font = header_font

        for r_idx, row in enumerate(sample_slice.itertuples(index=False), start=5):
            for c_idx, val in enumerate(row, start=2):
                cell = ws_data.cell(row=r_idx, column=c_idx, value=str(val) if pd.notna(val) else "")
                cell.border = thin_border

        # Auto-fit column widths across sheets
        for sheet in wb.worksheets:
            for col in sheet.columns:
                max_len = 0
                col_letter = get_column_letter(col[0].column)
                for cell in col:
                    if cell.value:
                        max_len = max(max_len, len(str(cell.value)))
                sheet.column_dimensions[col_letter].width = min(40, max(12, max_len + 3))

        bio = io.BytesIO()
        wb.save(bio)
        bio.seek(0)
        return bio.getvalue()

    @classmethod
    def generate_pdf_report(
        cls,
        df: pd.DataFrame,
        metadata: Dict[str, Any],
        quality_report: Dict[str, Any],
        kpis: List[Dict[str, Any]],
        executive_summary: str,
        insights: List[Dict[str, Any]]
    ) -> bytes:
        """
        Generate executive PDF report using ReportLab.
        Includes branding, quality indicators, KPI cards, and key narrative insights.
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()

        # Custom Paragraph Styles
        title_style = ParagraphStyle(
            'DocTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=22,
            leading=26,
            textColor=colors.HexColor('#1E3A8A'),
            spaceAfter=6
        )
        subtitle_style = ParagraphStyle(
            'DocSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#64748B'),
            spaceAfter=15
        )
        section_style = ParagraphStyle(
            'SectionHeader',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=14,
            leading=18,
            textColor=colors.HexColor('#1E3A8A'),
            spaceBefore=14,
            spaceAfter=8
        )
        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9.5,
            leading=14,
            textColor=colors.HexColor('#1E293B')
        )
        bullet_style = ParagraphStyle(
            'Bullet',
            parent=body_style,
            leftIndent=15,
            firstLineIndent=-10,
            spaceAfter=4
        )

        story = []

        # Header Title
        story.append(Paragraph("InsightFlow AI — Executive Intelligence Report", title_style))
        story.append(Paragraph(f"Generated on {datetime.now().strftime('%B %d, %Y at %H:%M')} | Dataset: {metadata.get('filename', 'Unknown')}", subtitle_style))
        story.append(Spacer(1, 10))

        # Executive Summary Box
        story.append(Paragraph("Executive Summary", section_style))
        story.append(Paragraph(executive_summary.replace('\n', '<br/>'), body_style))
        story.append(Spacer(1, 12))

        # Dataset Profile & Quality Snapshot Table
        story.append(Paragraph("Dataset & Data Quality Snapshot", section_style))
        q_score = quality_report.get("quality_score", 100.0)
        profile_data = [
            ["Metric", "Value", "Metric", "Value"],
            ["Total Observations", f"{metadata.get('row_count', len(df)):,}", "Data Quality Score", f"{q_score} / 100"],
            ["Total Dimensions", f"{metadata.get('col_count', len(df.columns)):,}", "Missing Value Rate", f"{quality_report.get('missing_summary', {}).get('overall_missing_pct', 0.0):.1f}%"],
            ["Memory Footprint", metadata.get("memory_usage_formatted", "N/A"), "Duplicate Records", f"{quality_report.get('duplicate_summary', {}).get('duplicate_rows_count', 0):,}"]
        ]
        t_profile = Table(profile_data, colWidths=[130, 130, 130, 130])
        t_profile.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A8A')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
            ('ALIGN', (3, 1), (3, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(t_profile)
        story.append(Spacer(1, 14))

        # Key Performance Indicators Table
        story.append(Paragraph("Key Performance Indicators (KPIs)", section_style))
        kpi_table_data = [["KPI Indicator", "Computed Value", "Calculation Method"]]
        for k in kpis:
            kpi_table_data.append([
                Paragraph(f"<b>{k.get('title', '')}</b>", body_style),
                Paragraph(f"<b>{str(k.get('value', ''))}</b>", body_style),
                Paragraph(k.get("calculation_method", ""), body_style)
            ])

        t_kpis = Table(kpi_table_data, colWidths=[140, 110, 270])
        t_kpis.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3B82F6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8.5),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(t_kpis)
        story.append(Spacer(1, 14))

        # Key Findings & Insights
        story.append(Paragraph("Key Analytical Discoveries & Evidence", section_style))
        for ins in insights[:6]:
            title = ins.get("title", "Observation")
            desc = ins.get("description", "")
            evidence = ins.get("evidence", "")
            p_text = f"<b>{title}:</b> {desc}"
            if evidence:
                p_text += f" <i>(Evidence: {evidence})</i>"
            story.append(Paragraph(f"• {p_text}", bullet_style))

        # Build document
        doc.build(story)
        buffer.seek(0)
        return buffer.getvalue()
