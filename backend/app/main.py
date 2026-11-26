import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.services.reconciler import get_reconciled_meetings


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load and reconcile source records at startup."""

    logger.info("Starting Event Sync Service")

    app.state.meetings = get_reconciled_meetings()

    logger.info(
        "Successfully loaded %s reconciled meetings",
        len(app.state.meetings),
    )

    yield

    logger.info("Stopping Event Sync Service")


app = FastAPI(
    title="Event Sync Service",
    description=(
        "A unified meeting reconciliation service "
        "for CRM and Calendar data sources, "
        "with conflict detection and field-level provenance."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# Register API routes before mounting static files.
app.include_router(router)


# Serve the compiled React frontend when available.
if (FRONTEND_DIST / "index.html").is_file():

    app.mount(
        "/",
        StaticFiles(
            directory=FRONTEND_DIST,
            html=True,
        ),
        name="frontend",
    )

else:

    @app.get("/", tags=["Root"])
    def root() -> dict[str, str]:
        return {
            "service": "Event Sync Service",
            "version": "1.0.0",
            "documentation": "/docs",
        }