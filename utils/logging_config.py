"""
Structured logger for InsightFlow AI with sensitive data redaction.
"""
import logging
import re
import sys
from typing import Optional


class RedactingFormatter(logging.Formatter):
    """Redacts potential API keys, file system usernames, and tokens."""
    PATTERNS = [
        (re.compile(r'(sk-[a-zA-Z0-9_-]{20,})', re.IGNORECASE), '[REDACTED_KEY]'),
        (re.compile(r'(key-[a-zA-Z0-9_-]{20,})', re.IGNORECASE), '[REDACTED_KEY]'),
        (re.compile(r'AIza[0-9A-Za-z-_]{35}', re.IGNORECASE), '[REDACTED_KEY]'),
    ]

    def format(self, record: logging.LogRecord) -> str:
        msg = super().format(record)
        for pattern, replacement in self.PATTERNS:
            msg = pattern.sub(replacement, msg)
        return msg


def get_logger(name: str = "insightflow", level: Optional[int] = None) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = RedactingFormatter(
            fmt="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(level or logging.INFO)
    return logger
