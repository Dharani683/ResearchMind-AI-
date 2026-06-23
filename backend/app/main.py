import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import verify_supabase_connection
from app.routes import auth, health, documents, outputs, agents, analytics
from app.core.exceptions import register_exception_handlers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name)
register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(outputs.router)
app.include_router(agents.router)
app.include_router(analytics.router)


@app.on_event("startup")
def on_startup():
    logger.info("Starting %s", settings.app_name)
    try:
        settings.validate_required()
        if verify_supabase_connection():
            logger.info("Supabase connection verified on startup")
        else:
            logger.error("Supabase connection verification failed on startup")
    except ValueError as exc:
        logger.error("Startup configuration error: %s", exc)


@app.get("/")
def root():
    return {"message": "ResearchMind AI backend is running"}
