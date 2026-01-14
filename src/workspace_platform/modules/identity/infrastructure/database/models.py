"""
Database Models for Identity Module

SQLAlchemy models for Tenant, Account, Integration, and IntegrationTool.
Refactored from Identity-based model to Integration-based model.
"""
from sqlalchemy import Column, String, DateTime, Boolean, Text, UniqueConstraint, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from workspace_platform.shared.database import Base


class TenantModel(Base):
    """Tenant database model"""
    __tablename__ = "tenants"
    
    id = Column(String, primary_key=True)  # UUID
    name = Column(String, unique=True, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Relationships
    accounts = relationship(
        "AccountModel",
        back_populates="tenant",
        cascade="all, delete-orphan"
    )


class AccountModel(Base):
    """Account (Gmail account) database model - renamed from Identity"""
    __tablename__ = "accounts"
    
    id = Column(String, primary_key=True, index=True)  # UUID
    tenant_id = Column(
        String,
        ForeignKey("tenants.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )
    email = Column(String, index=True, nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Constraint: Email unique per tenant
    __table_args__ = (
        UniqueConstraint('tenant_id', 'email', name='uix_tenant_email'),
    )
    
    # Relationships
    tenant = relationship("TenantModel", back_populates="accounts")
    integrations = relationship(
        "IntegrationModel",
        back_populates="account",
        cascade="all, delete-orphan"
    )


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


# Backward compatibility aliases (for migration period)
IdentityModel = AccountModel
SessionTokenModel = IntegrationModel  # Temporary alias for migration
