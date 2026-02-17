import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers import auth, dashboard, posts
from app.services.scheduler_service import scheduler_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: create DB tables, start scheduler. Shutdown: stop scheduler."""
    # Import models so they're registered with Base
    from app.models import LinkedInAccount, Post  # noqa: F401

    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created")

    scheduler_service.start()
    logger.info("Scheduler started")

    yield

    scheduler_service.shutdown()
    logger.info("Scheduler stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title="LinkedIn Post Agent",
        description="AI-powered LinkedIn post creation with human-in-the-loop approval",
        version="0.1.0",
        lifespan=lifespan,
    )

    # Session middleware for OAuth state and user session
    app.add_middleware(SessionMiddleware, secret_key=settings.secret_key)

    # Static files
    app.mount("/static", StaticFiles(directory="app/static"), name="static")

    # Routers
    app.include_router(auth.router)
    app.include_router(posts.router)
    app.include_router(dashboard.router)

    return app


app = create_app()
