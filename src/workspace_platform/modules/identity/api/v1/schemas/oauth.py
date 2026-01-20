"""
OAuth Schemas

Pydantic models for OAuth authorization requests/responses.
"""
from pydantic import BaseModel, Field
from typing import List


class AuthorizeRequest(BaseModel):
    """Request to start OAuth flow"""
    tenant_id: str = Field(..., description="Tenant ID")
    tenant_name: str = Field(..., description="Tenant name")
    service: str = Field(..., description="Service to authorize (gmail, sheets, calendar, etc.)")
    tools: List[str] = Field(default=[], description="Specific tools to enable (empty = all)")


class AuthorizeResponse(BaseModel):
    """Response with OAuth authorization URL"""
    authorization_url: str
