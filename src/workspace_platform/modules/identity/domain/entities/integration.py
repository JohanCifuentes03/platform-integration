"""
Integration Entity

Domain entity representing an MCP service connection.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from uuid import UUID


@dataclass
class Integration:
    """
    Integration entity.
    
    Represents an active MCP service connection for an account.
    Contains OAuth tokens and list of enabled tools.
    """
    id: UUID
    account_id: UUID
    service: str
    mcp_token: str
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_expiry: Optional[datetime] = None
    tools: List[str] = field(default_factory=list)
    created_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    is_active: bool = True
