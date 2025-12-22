"""
FastAPI application entry point.

This module creates the FastAPI app instance, configures middleware,
and registers route handlers.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.config.settings import settings
from src.infrastructure.persistence.database import init_database, close_database
from src.infrastructure.kubernetes.k8s_client import init_kubernetes, close_kubernetes


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager.

    Handles startup and shutdown events for initializing/closing
    database connections and Kubernetes clients.
    """
    # Startup: Initialize database and Kubernetes
    init_database()
    await init_kubernetes()

    yield

    # Shutdown: Close database and Kubernetes
    await close_database()
    await close_kubernetes()


# Create FastAPI application instance
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Database Provisioning API for on-demand PostgreSQL instance creation. "
        "Enables platform operators to provision, monitor, and manage PostgreSQL "
        "databases within a Kubernetes cluster."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# CORS middleware configuration
if settings.cors_enabled:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


# Register route handlers
# Health routes will be imported and registered here
from src.presentation.api.routes import health

app.include_router(health.router, tags=["Health"])

# Database routes will be registered later in Phase 3
# from src.presentation.api.routes import databases
# app.include_router(databases.router, prefix="/databases", tags=["Databases"])


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """
    Global exception handler for unhandled exceptions.

    Returns a consistent error response format.
    """
    return JSONResponse(
        status_code=500,
        content={
            "error": "InternalServerError",
            "message": "An unexpected error occurred",
            "details": str(exc) if settings.is_development() else None,
        },
    )
