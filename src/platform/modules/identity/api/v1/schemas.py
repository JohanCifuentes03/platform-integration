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


class AuthorizeResponse(BaseModel):
    """Response with OAuth authorization URL"""
    authorization_url: str


# Accounts (Identities)
class AccountInfo(BaseModel):
    """Information about a Google account"""
    identity_id: str
    user_email: str
    created_at: datetime
    active_sessions: int = 0


class AccountListResponse(BaseModel):
    """List of accounts for a tenant"""
    tenant_id: str
    accounts: List[AccountInfo]


# Sessions
class SessionCreateRequest(BaseModel):
    """Request to create a session token"""
    identity_id: str = Field(..., description="Identity ID")
    expires_in_days: int = Field(30, description="Expiration in days", ge=1, le=365)


class SessionResponse(BaseModel):
    """Session token response"""
    token: str
    identity_id: str
    created_at: datetime
    expires_at: datetime
    is_active: bool
    mcp_url: str


class SessionListResponse(BaseModel):
    """List of sessions"""
    sessions: List[SessionResponse]
