"""
Session Entity

Domain entity representing an MCP session token.
"""
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Session:
    """
    Session entity - represents an MCP session token.
    
    Each session belongs to one identity.
    """
    token: str                   # UUID token for MCP access
    identity_id: UUID            # FK to Identity
    
    created_at: datetime
    expires_at: datetime
    is_active: bool = True
