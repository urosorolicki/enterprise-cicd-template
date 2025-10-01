"""
Health check endpoints for monitoring and load balancer probes
"""

import asyncio
import time
import psutil
from typing import Dict, Any
from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel

from app.core.config import settings
from app.core.database import check_database_health
from app.core.cache import check_redis_health

router = APIRouter()

# =============================================================================
# Response Models
# =============================================================================

class HealthResponse(BaseModel):
    status: str
    timestamp: float
    uptime: float
    request_id: str

class DetailedHealthResponse(BaseModel):
    status: str
    timestamp: float
    uptime: float
    request_id: str
    version: str
    environment: str
    system: Dict[str, Any]
    dependencies: Dict[str, Dict[str, Any]]

# =============================================================================
# Health Check Endpoints
# =============================================================================

@router.get("/", response_model=HealthResponse)
async def health_check(request: Request):
    """
    Basic health check endpoint
    Returns simple OK status for load balancers
    """
    return HealthResponse(
        status="OK",
        timestamp=time.time(),
        uptime=time.time() - psutil.boot_time(),
        request_id=getattr(request.state, 'request_id', 'unknown')
    )

@router.get("/detailed", response_model=DetailedHealthResponse)
async def detailed_health_check(request: Request):
    """
    Detailed health check endpoint
    Returns comprehensive application health information
    """
    start_time = time.time()
    
    # System information
    memory = psutil.virtual_memory()
    cpu_percent = psutil.cpu_percent(interval=0.1)
    
    system_info = {
        "platform": psutil.LINUX if hasattr(psutil, 'LINUX') else 'unknown',
        "architecture": 'x64',  # Simplified
        "python_version": f"{psutil.version_info.major}.{psutil.version_info.minor}",
        "memory": {
            "total_mb": round(memory.total / 1024 / 1024, 2),
            "used_mb": round(memory.used / 1024 / 1024, 2),
            "available_mb": round(memory.available / 1024 / 1024, 2),
            "percent": memory.percent
        },
        "cpu": {
            "percent": cpu_percent,
            "count": psutil.cpu_count()
        },
        "disk": {
            "usage_percent": psutil.disk_usage('/').percent
        }
    }
    
    # Check dependencies
    dependencies = {}
    overall_status = "OK"
    
    # Database health
    try:
        db_health = await check_database_health()
        dependencies["database"] = db_health
        if db_health["status"] not in ["healthy", "disabled"]:
            overall_status = "DEGRADED"
    except Exception as e:
        dependencies["database"] = {"status": "error", "message": str(e)}
        overall_status = "DEGRADED"
    
    # Redis health
    try:
        redis_health = await check_redis_health()
        dependencies["redis"] = redis_health
        if redis_health["status"] not in ["healthy", "disabled"]:
            overall_status = "DEGRADED"
    except Exception as e:
        dependencies["redis"] = {"status": "error", "message": str(e)}
        overall_status = "DEGRADED"
    
    # If any critical dependency is down, mark as ERROR
    critical_errors = [
        dep for dep in dependencies.values() 
        if dep.get("status") == "error" or dep.get("status") == "unhealthy"
    ]
    
    if critical_errors:
        overall_status = "ERROR"
    
    response_data = DetailedHealthResponse(
        status=overall_status,
        timestamp=time.time(),
        uptime=time.time() - psutil.boot_time(),
        request_id=getattr(request.state, 'request_id', 'unknown'),
        version="1.0.0",
        environment=settings.environment,
        system=system_info,
        dependencies=dependencies
    )
    
    # Return appropriate status code
    if overall_status == "ERROR":
        return Response(
            content=response_data.model_dump_json(),
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            media_type="application/json"
        )
    
    return response_data

@router.get("/live")
async def liveness_probe(request: Request):
    """
    Liveness probe endpoint
    Used by Kubernetes to determine if the container should be restarted
    """
    return {
        "status": "ALIVE",
        "timestamp": time.time(),
        "request_id": getattr(request.state, 'request_id', 'unknown')
    }

@router.get("/ready")
async def readiness_probe(request: Request):
    """
    Readiness probe endpoint
    Used by Kubernetes to determine if the container is ready to receive traffic
    """
    # Check if all critical dependencies are available
    is_ready = True
    checks = {}
    
    try:
        # Check database connectivity
        if settings.database_url:
            db_health = await check_database_health()
            checks["database"] = db_health
            if db_health["status"] not in ["healthy", "disabled"]:
                is_ready = False
        
        # Check Redis connectivity
        if settings.redis_url:
            redis_health = await check_redis_health()
            checks["redis"] = redis_health
            if redis_health["status"] not in ["healthy", "disabled"]:
                is_ready = False
        
        # Application-specific readiness checks
        checks["application"] = {"status": "ready"}
        
    except Exception as e:
        is_ready = False
        checks["error"] = str(e)
    
    response_data = {
        "status": "READY" if is_ready else "NOT_READY",
        "timestamp": time.time(),
        "checks": checks,
        "request_id": getattr(request.state, 'request_id', 'unknown')
    }
    
    if not is_ready:
        return Response(
            content=response_data,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            media_type="application/json"
        )
    
    return response_data

@router.get("/startup")
async def startup_probe(request: Request):
    """
    Startup probe endpoint
    Used by Kubernetes during container startup
    """
    # Check if application has completed initialization
    startup_time = time.time() - psutil.boot_time()
    is_started = startup_time > 10  # Application considered started after 10 seconds
    
    response_data = {
        "status": "STARTED" if is_started else "STARTING",
        "uptime": startup_time,
        "timestamp": time.time(),
        "request_id": getattr(request.state, 'request_id', 'unknown')
    }
    
    if not is_started:
        return Response(
            content=response_data,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            media_type="application/json"
        )
    
    return response_data

@router.get("/ping")
async def ping():
    """
    Simple ping endpoint for basic connectivity testing
    """
    return {"message": "pong", "timestamp": time.time()}

@router.get("/version")
async def version_info():
    """
    Application version information
    """
    return {
        "version": "1.0.0",
        "environment": settings.environment,
        "build_time": "2024-01-01T00:00:00Z",  # Would be set during build
        "git_commit": "abc123",  # Would be set during build
        "timestamp": time.time()
    }
