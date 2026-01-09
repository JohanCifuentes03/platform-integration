"""
Pydantic schemas for Management API requests and responses.

Updated to include all required response models with proper Field descriptions.
"""
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List
from datetime import datetime


class IdentityBase(BaseModel):
    """Base schema for Identity"""
    user_email: str
    tenant_id: str


class IdentityCreate(IdentityBase):
    """Schema for creating a new identity"""
    pass


class Identity(IdentityBase):
    """Full Identity schema with database fields"""
    id: str
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class SessionTokenCreate(BaseModel):
    """Request schema for creating a session token"""
    identity_id: str = Field(..., description="Identity ID to create session for")
    expires_in_days: int = Field(30, description="Token expiration in days (default: 30)")


class SessionToken(BaseModel):
    """Base SessionToken schema"""
    token: str
    identity_id: str
    created_at: datetime
    expires_at: Optional[datetime]
    is_active: bool
    
    model_config = ConfigDict(from_attributes=True)


class SessionTokenResponse(SessionToken):
    """Response schema that includes the MCP URL and connection instructions"""
    mcp_url: str = Field(..., description="MCP server connection URL")
    connection_instructions: str = Field(..., description="How to connect with this token")


class AuthorizeRequest(BaseModel):
    """Request to start OAuth flow"""
    tenant_id: str = Field(..., description="Unique tenant identifier")
    user_email: Optional[str] = Field(None, description="Optional user email hint")
    scopes: Optional[List[str]] = Field(None, description="Optional OAuth scopes to request")


class AuthorizeResponse(BaseModel):
    """Response containing OAuth authorization URL"""
    authorization_url: str = Field(..., description="URL for user to visit and authorize")


class CallbackResponse(BaseModel):
    """Response from OAuth callback"""
    status: str = Field(..., description="Status of the callback (e.g., 'success')")
    message: str = Field(..., description="Human-readable message")
    tenant_id: str = Field(..., description="Tenant identifier")
    user_email: str = Field(..., description="Authenticated user email")
    identity_id: str = Field(..., description="Identity ID created/updated")
