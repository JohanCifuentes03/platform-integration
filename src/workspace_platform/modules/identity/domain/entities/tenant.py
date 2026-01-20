"""
Tenant Entity

Domain entity representing a tenant (organization).
"""
from dataclasses import dataclass
from datetime import datetime


@dataclass
class Tenant:
    """
    Tenant entity.
    
    A tenant can have 0 to N Google accounts (Identities).
    """
    id: str
    name: str                    # Unique tenant name (e.g., "johancompany")
    created_at: datetime
    is_active: bool = True
