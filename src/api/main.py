"""FastAPI app factory. Route handlers only map requests/responses — all
logic lives in src/api/deps.py and the db models, so it stays unit-testable
without spinning up the HTTP layer."""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.db.models import Base  # noqa: F401 — import registers tables on Base.metadata
from src.api.db.session import engine
from src.api.routers import alerts, auth, explain, flows, reports, system
from src.api.security import get_current_user


@asynccontextmanager
async def _lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="SentinelAI API",
        description="Serves the Phase 2 XGBoost intrusion-detection model "
        "against a simulated live flow stream.",
        version="0.1.0",
        lifespan=_lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    protected = [Depends(get_current_user)]

    app.include_router(auth.router)
    app.include_router(system.router)  # /health is open; others self-protect (see system.py)
    app.include_router(flows.router, dependencies=protected)
    app.include_router(alerts.router, dependencies=protected)
    app.include_router(explain.router, dependencies=protected)
    app.include_router(reports.router, dependencies=protected)

    return app


app = create_app()
