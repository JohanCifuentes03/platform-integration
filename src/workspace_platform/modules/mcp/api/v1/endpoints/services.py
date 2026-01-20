"""
Service Discovery Endpoints

Endpoints for listing available services and tools.
"""
from fastapi import APIRouter, HTTPException

from workspace_platform.modules.mcp.api.v1.schemas.services import (
    ServiceInfo,
    ToolInfo,
    ServiceDetailResponse,
    ServicesListResponse
)
from workspace_platform.modules.mcp.domain.registry import (
    get_all_services,
    get_service,
    get_tools_for_service,
)

router = APIRouter()


@router.get("/services", response_model=ServicesListResponse)
async def list_services():
    """
    List all available services (Gmail, Calendar, Sheets, etc.)
    
    Returns basic info about each service without tool details.
    """
    services = get_all_services()
    return ServicesListResponse(services=services)


@router.get("/services/{service_id}", response_model=ServiceDetailResponse)
async def get_service_detail(service_id: str):
    """
    Get detailed information about a specific service.
    
    Includes list of all available tools for the service.
    """
    service = get_service(service_id)
    if not service:
        raise HTTPException(status_code=404, detail=f"Service '{service_id}' not found")
    
    return ServiceDetailResponse(
        id=service["id"],
        name=service["name"],
        description=service["description"],
        tools=[ToolInfo(**t) for t in service["tools"]]
    )
