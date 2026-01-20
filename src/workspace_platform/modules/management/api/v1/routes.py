"""
Management API Routes

System health, metrics, and info endpoints.
"""
from fastapi import APIRouter
import os
from datetime import datetime

router = APIRouter(prefix="/management", tags=["management"])

# Track server start time
_server_start_time = datetime.utcnow()


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/info")
async def server_info():
    """Server information"""
    uptime = (datetime.utcnow() - _server_start_time).total_seconds()
    
    return {
        "name": "Google Workspace MCP Server",
        "version": "2.0.0",
        "architecture": "modular-monolith",
        "auth_method": "OAuth 2.1",
        "uptime_seconds": uptime,
        "modules": ["identity", "mcp", "management"]
    }


@router.get("/metrics")
async def metrics():
    """Basic metrics"""
    uptime = (datetime.utcnow() - _server_start_time).total_seconds()
    
    return {
        "uptime_seconds": uptime,
        "server_start_time": _server_start_time.isoformat(),
        # TODO: Add more metrics (request count, error rate, etc.)
    }
