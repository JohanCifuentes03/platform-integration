"""
API Schemas for Identity Module

Pydantic models for request/response.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# OAuth Authorization
class AuthorizeRequest(BaseModel):
    """Request to start OAuth flow"""
    tenant_id: str = Field(..., description="Tenant identifier")
    service: str = Field(..., description="Service to authorize (gmail, sheets, calendar, etc.)")
    tools: List[str] = Field(default=[], description="Specific tools to enable (empty = all)")


class AuthorizeResponse(BaseModel):
    """Response with OAuth authorization URL"""
    authorization_url: str


# Accounts
class AccountInfo(BaseModel):
    """Information about a Google account"""
    identity_id: str
    user_email: str
    created_at: datetime
    active_sessions: int = 0  # Actually counts integrations


class AccountListResponse(BaseModel):
    """List of accounts for a tenant"""
    tenant_id: str
    accounts: List[AccountInfo]


# Integrations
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


