import logging

from supabase import Client, create_client

from app.core.config import settings

logger = logging.getLogger(__name__)

_client: Client | None = None


def get_supabase() -> Client:
    global _client

    if _client is None:
        settings.validate_required()

        logger.info("Initializing Supabase client for %s", settings.supabase_url)

        try:
            _client = create_client(settings.supabase_url, settings.supabase_key)
            logger.info("Supabase client initialized successfully")
        except Exception as exc:
            logger.exception(
                "Failed to initialize Supabase client: %s",
                exc,
            )
            raise

    return _client


def verify_supabase_connection() -> bool:
    """Verify Supabase connectivity and that the users table is reachable."""
    try:
        supabase = get_supabase()
        result = supabase.table("users").select("id").limit(1).execute()
        logger.info(
            "Supabase connection verified — users table reachable (sample rows: %d)",
            len(result.data or []),
        )
        return True
    except Exception as exc:
        logger.exception(
            "Supabase connection verification failed: %s",
            exc,
        )
        return False
