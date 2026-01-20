"""
Integration Schemas

Pydantic models for integration-related requests/responses.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class IntegrationCreateRequest(BaseModel):
    """Request to create an integration via OAuth"""
    tenant_id: str = Field(..., description="Tenant identifier")
    service: str = Field(..., description="Service (gmail, sheets, calendar, etc.)")
    tools: List[str] = Field(default=[], description="Tools to enable (empty = all)")


class IntegrationInfo(BaseModel):
    """Information about an integration"""
    integration_id: str
    account_id: str
    service: str
    mcp_token: str
    tools: List[str]
    email: str
    created_at: datetime
    expires_at: Optional[datetime] = None
    is_active: bool = True


class IntegrationListResponse(BaseModel):
    """List of integrations"""
    integrations: List[IntegrationInfo]
