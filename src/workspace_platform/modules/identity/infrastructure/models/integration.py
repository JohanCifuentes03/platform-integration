"""
Integration Model

SQLAlchemy model for Integration.
"""
from sqlalchemy import Column, String, DateTime, Boolean, Text, UniqueConstraint, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from workspace_platform.shared.database import Base


class IntegrationModel(Base):
    """Integration - MCP integration for a specific service"""
    __tablename__ = "integrations"
    
    id = Column(String, primary_key=True, index=True)  # UUID
    account_id = Column(
        String,
        ForeignKey("accounts.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )
    service = Column(String, nullable=False)  # gmail, sheets, calendar, etc.
    mcp_token = Column(String, unique=True, nullable=False, index=True)  # Token for MCP access
    
    # OAuth tokens (encrypted)
    access_token = Column(Text, nullable=True)
    refresh_token = Column(Text, nullable=True)
    token_expiry = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=True)  # Integration expiration
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Constraint: One integration per service per account
    __table_args__ = (
        UniqueConstraint('account_id', 'service', name='uix_account_service'),
    )
    
    # Relationships
    account = relationship("AccountModel", back_populates="integrations")
    tools = relationship(
        "IntegrationToolModel",
        back_populates="integration",
        cascade="all, delete-orphan"
    )


class IntegrationToolModel(Base):
    """Tools enabled for an integration"""
    __tablename__ = "integration_tools"
    
    integration_id = Column(
        String,
        ForeignKey("integrations.id", ondelete="CASCADE"),
        primary_key=True
    )
    tool_name = Column(String, primary_key=True)
    
    # Relationships
    integration = relationship("IntegrationModel", back_populates="tools")
