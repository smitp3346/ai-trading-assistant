from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


_BACKEND_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(_BACKEND_ENV_PATH)


def _csv_env(name: str, default: str) -> list[str]:
    raw = os.getenv(name, default)
    values = [item.strip() for item in raw.split(",") if item.strip()]
    return values or ["*"]


@dataclass(frozen=True)
class Settings:
    app_name: str = "AI Market Predictor"
    api_prefix: str = ""
    cors_origins: list[str] = field(default_factory=lambda: _csv_env("CORS_ORIGINS", "*"))
    update_interval_seconds: int = int(os.getenv("UPDATE_INTERVAL_SECONDS", "30"))
    news_refresh_minutes: int = int(os.getenv("NEWS_REFRESH_MINUTES", "15"))
    decision_time_ist: str = os.getenv("DECISION_TIME_IST", "09:07")
    finbert_model: str = os.getenv("FINBERT_MODEL", "")
    torch_model_path: str = os.getenv("TORCH_MODEL_PATH", "")
    timezone: str = os.getenv("APP_TIMEZONE", "Asia/Kolkata")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./news_sentiment.db")
    clear_news_on_startup: bool = os.getenv("CLEAR_NEWS_ON_STARTUP", "true").lower() in {"1", "true", "yes", "on"}
    rss_feeds: list[str] = field(
        default_factory=lambda: [
            "https://www.moneycontrol.com/rss/MCtopnews.xml",
            "https://economictimes.indiatimes.com/rssfeeds/1977021501.cms",
            "https://www.reutersagency.com/feed/?taxonomy=best-topics&post_type=best-topics",
            "https://www.investing.com/rss/news_25.rss",
        ]
    )
    source_weights: dict[str, float] = field(
        default_factory=lambda: {
            "MoneyControl": 0.88,
            "Economic Times": 0.92,
            "Reuters": 1.0,
            "Investing.com": 0.84,
        }
    )
    dedupe_threshold: float = float(os.getenv("NEWS_DEDUPE_THRESHOLD", "0.86"))
    rss_user_agent: str = os.getenv("RSS_USER_AGENT", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) CodexNewsBot/1.0")


settings = Settings()
