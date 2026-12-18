"""
Agent Orchestrator.
Coordinates the end-to-end analytical workflow across profiling, data quality,
deep analysis, KPI synthesis, chart recommendation, insight generation, and reporting.
"""
from typing import Dict, List, Any, Optional
import time
import pandas as pd

from agents.profiling_agent import ProfilingAgent
from agents.quality_agent import QualityAgent
from agents.analysis_agent import AnalysisAgent
from agents.kpi_agent import KPIAgent
from agents.chart_agent import ChartAgent
from agents.insight_agent import InsightAgent
from agents.question_agent import QuestionAgent
from agents.report_agent import ReportAgent
from utils.logging_config import get_logger

logger = get_logger("orchestrator")


class AgentOrchestrator:
    """Central coordinator for all analytical agents."""

    def __init__(self):
        self.pipeline_logs: List[Dict[str, Any]] = []

    def run_pipeline(
        self,
        df: pd.DataFrame,
        metadata: Dict[str, Any],
        primary_metric: Optional[str] = None,
        target_date: Optional[str] = None,
        is_dark: bool = True
    ) -> Dict[str, Any]:
        """
        Execute full multi-agent analytical pipeline sequentially with timing.
        """
        start_total = time.time()
        self.pipeline_logs = []

        # 1. Profiling Agent
        t0 = time.time()
        prof_agent = ProfilingAgent(df, metadata)
        profile_res = prof_agent.run()
        self._log_stage("Dataset Profiler", "Completed", time.time() - t0)

        # 2. Quality Agent
        t0 = time.time()
        qual_agent = QualityAgent(df)
        quality_res = qual_agent.run()
        self._log_stage("Data Quality Analyzer", "Completed", time.time() - t0)

        # 3. Analysis Agent
        t0 = time.time()
        anal_agent = AnalysisAgent(df, profile_res)
        analysis_res = anal_agent.run()
        self._log_stage("Exploratory Data Analyst", "Completed", time.time() - t0)

        # 4. KPI Agent
        t0 = time.time()
        # Resolve metrics
        chosen_metric = primary_metric or (profile_res["candidate_metrics"][0] if profile_res["candidate_metrics"] else None)
        chosen_date = target_date or (profile_res["candidate_dates"][0] if profile_res["candidate_dates"] else None)
        kpi_agent = KPIAgent(df, primary_metric=chosen_metric, target_date=chosen_date)
        kpis_res = kpi_agent.run()
        self._log_stage("KPI Generation Engine", "Completed", time.time() - t0)

        # 5. Chart Recommendation Agent
        t0 = time.time()
        chart_agent = ChartAgent(df, profile_res, analysis_res, is_dark=is_dark)
        charts_res = chart_agent.run()
        self._log_stage("Chart Recommendation Engine", "Completed", time.time() - t0)

        # 6. Insight Generation Agent
        t0 = time.time()
        insight_agent = InsightAgent(df, profile_res, quality_res, kpis_res, analysis_res)
        insights_res = insight_agent.run()
        self._log_stage("Insight Generation Engine", "Completed", time.time() - t0)

        total_duration = time.time() - start_total
        logger.info(f"Full multi-agent analysis finished in {total_duration:.2f}s")

        return {
            "profile": profile_res,
            "quality": quality_res,
            "analysis": analysis_res,
            "kpis": kpis_res,
            "charts": charts_res,
            "insights": insights_res,
            "chosen_metric": chosen_metric,
            "chosen_date": chosen_date,
            "pipeline_logs": self.pipeline_logs,
            "total_duration_sec": round(total_duration, 2)
        }

    def _log_stage(self, stage_name: str, status: str, duration: float):
        entry = {
            "stage": stage_name,
            "status": status,
            "duration": f"{duration:.3f}s"
        }
        self.pipeline_logs.append(entry)
        logger.info(f"Agent stage [{stage_name}] {status} in {duration:.3f}s")

    @staticmethod
    def get_question_agent(df: pd.DataFrame, profile: Dict[str, Any], is_dark: bool = True) -> QuestionAgent:
        return QuestionAgent(df, profile, is_dark=is_dark)

    @staticmethod
    def get_report_agent(
        df: pd.DataFrame,
        metadata: Dict[str, Any],
        quality: Dict[str, Any],
        kpis: List[Dict[str, Any]],
        insights: Dict[str, Any],
        stats_df: pd.DataFrame
    ) -> ReportAgent:
        return ReportAgent(
            df=df,
            metadata=metadata,
            quality=quality,
            kpis=kpis,
            insights=insights,
            stats_df=stats_df
        )
