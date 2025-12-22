"""
Health check endpoints for API service monitoring.

These endpoints are used by Kubernetes liveness and readiness probes,
and by monitoring systems to verify service health.
"""

from datetime import datetime, timezone
from typing import Dict, Any

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from src.config.settings import settings
from src.infrastructure.persistence.database import _engine as db_engine
from src.infrastructure.kubernetes.k8s_client import _api_client as k8s_client

router = APIRouter()


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Health check",
    description="Basic health check endpoint. Returns 200 OK if the service is running.",
    response_description="Service health status",
)
async def health_check() -> Dict[str, Any]:
    """
    Basic health check endpoint.

    This endpoint always returns 200 OK if the service is running.
    Used for Kubernetes liveness probe.

    Returns:
        dict: Health status with timestamp

    Example response:
        {
            "status": "healthy",
            "timestamp": "2025-12-22T10:00:00Z",
            "service": "PGaaS",
            "version": "0.1.0"
        }
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": settings.app_name,
        "version": settings.app_version,
    }


@router.get(
    "/ready",
    summary="Readiness check",
    description=(
        "Readiness check endpoint. Returns 200 OK if service is ready to handle requests "
        "(database and Kubernetes connections are healthy). Returns 503 if not ready."
    ),
    response_description="Service readiness status",
    responses={
        200: {
            "description": "Service is ready",
            "content": {
                "application/json": {
                    "example": {
                        "status": "ready",
                        "timestamp": "2025-12-22T10:00:00Z",
                        "checks": {
                            "database": "connected",
                            "kubernetes": "connected"
                        }
                    }
                }
            }
        },
        503: {
            "description": "Service is not ready",
            "content": {
                "application/json": {
                    "example": {
                        "status": "not_ready",
                        "timestamp": "2025-12-22T10:00:00Z",
                        "checks": {
                            "database": "disconnected",
                            "kubernetes": "connected"
                        },
                        "error": "Database connection failed"
                    }
                }
            }
        }
    }
)
async def readiness_check() -> JSONResponse:
    """
    Readiness check endpoint.

    Verifies that the service is ready to handle requests by checking:
    - Database connection is available
    - Kubernetes client is initialized

    Used for Kubernetes readiness probe to determine if the pod should
    receive traffic.

    Returns:
        JSONResponse: Readiness status with dependency checks
            - 200 OK if all dependencies are ready
            - 503 Service Unavailable if any dependency is not ready
    """
    checks = {}
    errors = []
    is_ready = True

    # Check database connection
    try:
        if db_engine is None:
            checks["database"] = "not_initialized"
            errors.append("Database engine not initialized")
            is_ready = False
        else:
            # Try to acquire a connection to verify database is accessible
            async with db_engine.connect() as conn:
                await conn.execute("SELECT 1")
            checks["database"] = "connected"
    except Exception as e:
        checks["database"] = "disconnected"
        errors.append(f"Database check failed: {str(e)}")
        is_ready = False

    # Check Kubernetes client
    try:
        if k8s_client is None:
            checks["kubernetes"] = "not_initialized"
            errors.append("Kubernetes client not initialized")
            is_ready = False
        else:
            checks["kubernetes"] = "connected"
    except Exception as e:
        checks["kubernetes"] = "disconnected"
        errors.append(f"Kubernetes check failed: {str(e)}")
        is_ready = False

    response_data = {
        "status": "ready" if is_ready else "not_ready",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checks": checks,
    }

    if not is_ready:
        response_data["error"] = "; ".join(errors)

    return JSONResponse(
        status_code=status.HTTP_200_OK if is_ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=response_data,
    )
