"""
KPI Agent.
Selects and computes grounded, explainable KPI cards dynamically.
"""
from typing import Dict, List, Any, Optional
import pandas as pd
from core.metrics import MetricEngine, KPICard
from utils.logging_config import get_logger

logger = get_logger("kpi_agent")


class KPIAgent:
    """Agent responsible for selecting and calculating KPI cards."""

    def __init__(self, df: pd.DataFrame, primary_metric: Optional[str] = None, target_date: Optional[str] = None):
        self.df = df
        self.primary_metric = primary_metric
        self.target_date = target_date

    def run(self) -> List[Dict[str, Any]]:
        """Compute KPI cards and return serializable dictionaries."""
        logger.info("Computing dynamic KPI cards")
        cards = MetricEngine.generate_kpis(
            df=self.df,
            primary_metric=self.primary_metric,
            target_date=self.target_date
        )
        return [c.to_dict() for c in cards]
