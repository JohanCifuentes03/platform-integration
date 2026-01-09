"""
Identity Entity

Domain entity representing a Google account within a tenant.
"""
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID
from typing import Optional, List


@dataclass
class Identity:
    """
    Identity entity - represents a Google account.
    
    Each tenant can have multiple identities (Google accounts).
    Each identity can have multiple sessions.
    """
    id: UUID
    tenant_id: UUID              # FK to Tenant
    user_email: str              # Google account email
    
    # OAuth credentials (stored encrypted)
    access_token: str
    refresh_token: str
    token_uri: Optional[str] = None
    client_id: Optional[str] = None
    client_secret: Optional[str] = None
    scopes: Optional[List[str]] = None
    expiry: Optional[datetime] = None
    
    created_at: datetime = None
    updated_at: datetime = None
