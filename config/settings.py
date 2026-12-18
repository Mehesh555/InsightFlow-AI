"""
Application configuration and global settings.
Supports loading environment variables safely via python-dotenv.
"""
from dataclasses import dataclass, field
import os
from pathlib import Path
from typing import List, Dict, Any
from dotenv import load_dotenv

# Load .env file from project root if it exists
project_root = Path(__file__).resolve().parent.parent
env_path = project_root / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)


@dataclass
class Settings:
    APP_NAME: str = "InsightFlow AI"
    APP_TAGLINE: str = "Autonomous Data Analyst Agent"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "False").lower() in ("true", "1", "t")

    # Upload & Processing limits
    MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "100"))
    MAX_UPLOAD_SIZE_BYTES: int = 100 * 1024 * 1024
    SUPPORTED_EXTENSIONS: List[str] = field(default_factory=lambda: [".csv", ".xlsx", ".xls"])
    MAX_PREVIEW_ROWS: int = 20
    LARGE_DATASET_ROW_THRESHOLD: int = 50000
    VISUALIZATION_SAMPLE_SIZE: int = 2500
    MAX_CATEGORIES_FOR_BAR: int = 10
    MAX_CATEGORIES_FOR_COLOR: int = 6
    MAX_CATEGORIES_FOR_BOX: int = 8
    MAX_EXECUTIVE_CHARTS: int = 5
    IDENTIFIER_CARDINALITY_RATIO: float = 0.75

    # Data Quality Thresholds
    OUTLIER_IQR_MULTIPLIER: float = 1.5
    OUTLIER_ZSCORE_THRESHOLD: float = 3.0
    HIGH_CARDINALITY_RATIO: float = 0.5
    HIGH_CARDINALITY_MAX_COUNT: int = 50
    MISSING_VALUE_ALERT_THRESHOLD: float = 0.05  # 5%
    HIGH_MISSING_VALUE_THRESHOLD: float = 0.30   # 30%

    # LLM Settings (Optional)
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

    @property
    def has_llm_configured(self) -> bool:
        return bool(self.OPENAI_API_KEY or self.ANTHROPIC_API_KEY or self.GEMINI_API_KEY)

    # Plotly Themes & Palettes (Modern Enterprise Dark SaaS)
    PALETTES: Dict[str, List[str]] = field(default_factory=lambda: {
        "primary": ["#6366F1", "#06B6D4", "#10B981", "#3B82F6", "#F59E0B", "#F43F5E", "#A855F7", "#38BDF8"],
        "gradient": ["#818CF8", "#6366F1", "#4F46E5", "#4338CA", "#3730A3"],
        "cyan_gradient": ["#22D3EE", "#06B6D4", "#0891B2", "#0E7490", "#155E75"],
        "diverging": ["#EF4444", "#F97316", "#FBBF24", "#34D399", "#10B981"]
    })

    # SaaS Design System Constants
    COLOR_BG_DARK: str = "#080D1B"
    COLOR_SIDEBAR_DARK: str = "#0B1020"
    COLOR_CARD_DARK: str = "#111A2D"
    COLOR_BORDER_DARK: str = "#202B42"
    COLOR_PRIMARY: str = "#6366F1"
    COLOR_CYAN: str = "#06B6D4"
    COLOR_SUCCESS: str = "#10B981"
    COLOR_DANGER: str = "#EF4444"
    COLOR_TEXT: str = "#F8FAFC"
    COLOR_MUTED: str = "#94A3B8"


settings = Settings()
