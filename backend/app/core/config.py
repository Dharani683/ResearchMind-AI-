import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ENV_PATH = BACKEND_DIR / ".env"

loaded = load_dotenv(ENV_PATH)
if loaded:
    logger.info("Loaded environment from %s", ENV_PATH)
elif ENV_PATH.exists():
    logger.warning("Environment file exists at %s but no variables were loaded", ENV_PATH)
else:
    logger.warning("Environment file not found at %s", ENV_PATH)


class Settings(BaseModel):
    app_name: str = os.getenv("APP_NAME", "ResearchMind AI")
    frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:5173")
    supabase_url: str = os.getenv("SUPABASE_URL", "")
    supabase_key: str = os.getenv("SUPABASE_KEY", "")
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")

    def validate_required(self) -> None:
        missing = []
        if not self.supabase_url:
            missing.append("SUPABASE_URL")
        if not self.supabase_key:
            missing.append("SUPABASE_KEY")
        if not self.jwt_secret_key:
            missing.append("JWT_SECRET_KEY")
        if not self.gemini_api_key:
            missing.append("GEMINI_API_KEY")
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")


settings = Settings()

if settings.supabase_url:
    logger.info("Supabase URL configured: %s", settings.supabase_url)
else:
    logger.error("SUPABASE_URL is not set — check %s", ENV_PATH)

if settings.supabase_key:
    logger.info("Supabase key configured (length=%d)", len(settings.supabase_key))
else:
    logger.error("SUPABASE_KEY is not set — check %s", ENV_PATH)

if settings.jwt_secret_key:
    logger.info("JWT secret key configured")
else:
    logger.error("JWT_SECRET_KEY is not set — check %s", ENV_PATH)
