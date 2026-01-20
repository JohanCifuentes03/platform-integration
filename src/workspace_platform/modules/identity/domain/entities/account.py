"""
Account Entity

Domain entity representing a user account (Google user).
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from uuid import UUID


@dataclass
class Account:
    """
    Account entity.
    
    Represents a Google user linked to a tenant.
    An account can have multiple integrations (services).
    """
    id: UUID
    tenant_id: UUID
    email: str
    created_at: datetime
    updated_at: Optional[datetime] = None
