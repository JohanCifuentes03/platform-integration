from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class IdentityBase(BaseModel):
    user_email: str
    tenant_id: str

class IdentityCreate(IdentityBase):
    pass

class Identity(IdentityBase):
    id: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        orm_mode = True

class SessionTokenCreate(BaseModel):
    identity_id: str
    expires_in_days: int = 30

class SessionToken(BaseModel):
    token: str
    identity_id: str
    created_at: datetime
    expires_at: Optional[datetime]
    is_active: bool
    
    class Config:
        orm_mode = True

class AuthorizeRequest(IdentityBase):
    """Request to start OAuth flow"""
    scopes: Optional[List[str]] = None
