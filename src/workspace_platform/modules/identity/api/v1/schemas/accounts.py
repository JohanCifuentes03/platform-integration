"""
Account Schemas

Pydantic models for account-related requests/responses.
"""
from pydantic import BaseModel
from typing import List
from datetime import datetime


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
