"""
Service Discovery Schemas

Pydantic models for service and tool discovery API.
"""
from pydantic import BaseModel
from typing import List


class ServiceInfo(BaseModel):
    """Basic service information"""
    id: str
    name: str
    description: str


class ToolInfo(BaseModel):
    """Tool information"""
    id: str
    name: str
    category: str


class ServiceDetailResponse(BaseModel):
    """Detailed service information with tools"""
    id: str
    name: str
    description: str
    tools: List[ToolInfo]


class ServicesListResponse(BaseModel):
    """List of available services"""
    services: List[ServiceInfo]
