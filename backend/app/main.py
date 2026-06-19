"""FastAPI application entrypoint."""
from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import settings
from app.services.exceptions import DomainValidationError, EntityNotFoundError
from app.services.scheduling.scheduler import shutdown_scheduler, start_scheduler

logging.basicConfig(level=logging.INFO)


async def _maybe_start_zmq_bridge():
    """Start the ZeroMQ ROUTER bridge only when EXECUTION_TRANSPORT=zmq."""
    if settings.execution_transport != "zmq":
        return None
    from app.services.execution.zmq_bridge import init_bridge

    bridge = init_bridge(settings.zmq_bind_address, settings.zmq_request_timeout_ms)
    await bridge.start()
    return bridge


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # Schedule generation runs only if SCHEDULER_ENABLED=true. It prepares
    # entry schedules; it never executes trades.
    start_scheduler()
    bridge = await _maybe_start_zmq_bridge()
    try:
        yield
    finally:
        if bridge is not None:
            await bridge.stop()
        shutdown_scheduler()


app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    description="Cross-broker news trading platform — Python brain, MT5 hands.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(EntityNotFoundError)
async def _entity_not_found(_: Request, exc: EntityNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(DomainValidationError)
async def _domain_validation(_: Request, exc: DomainValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": exc.message})


app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}
