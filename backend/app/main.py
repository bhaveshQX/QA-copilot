"""QA Copilot - FastAPI Application Entry Point."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db, close_db
from app.utils.cache import close_cache
from app.api import ai_routes, project_routes, test_routes, report_routes, jira_routes

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")

    # Initialize database tables
    await init_db()
    logger.info("Database initialized")

    yield

    # Cleanup
    await close_db()
    await close_cache()
    logger.info("Shutdown complete")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered Testing Intelligence Platform",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(ai_routes.router, prefix="/api")
app.include_router(project_routes.router, prefix="/api")
app.include_router(test_routes.router, prefix="/api")
app.include_router(report_routes.router, prefix="/api")
app.include_router(jira_routes.router, prefix="/api")


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


# CI/CD Webhook endpoint
@app.post("/api/webhooks/ci")
async def ci_webhook(payload: dict):
    """
    Receive CI/CD pipeline results and trigger analysis.
    Supports: Jenkins, GitHub Actions, GitLab CI webhook formats.
    """
    logger.info(f"CI webhook received: {payload.get('source', 'unknown')}")
    # TODO: Parse webhook payload and trigger report analysis
    return {"received": True, "message": "Webhook processed (stub)"}
