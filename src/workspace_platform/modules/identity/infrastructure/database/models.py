"""
Database Models for Identity Module

SQLAlchemy models for Tenant, Identity, and Session.
Migrated from db/models.py - OAuth 2.1 only.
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
    identities = relationship(
        "IdentityModel",
        back_populates="tenant",
        cascade="all, delete-orphan"
    )


class IdentityModel(Base):
    """Identity (Google Account) database model"""
    __tablename__ = "identities"
    
    id = Column(String, primary_key=True, index=True)  # UUID
    tenant_id = Column(
        String,
        ForeignKey("tenants.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )
    user_email = Column(String, index=True, nullable=False)
    
    # Encrypted OAuth credentials
    access_token = Column(Text, nullable=True)   # Encrypted
    refresh_token = Column(Text, nullable=True)  # Encrypted
    token_uri = Column(String, nullable=True)
    client_id = Column(String, nullable=True)
    client_secret = Column(String, nullable=True)
    scopes = Column(Text, nullable=True)  # JSON list of scopes
    expiry = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Constraint: Email unique per tenant
    __table_args__ = (
        UniqueConstraint('tenant_id', 'user_email', name='uix_tenant_user_email'),
    )
    
    # Relationships
    tenant = relationship("TenantModel", back_populates="identities")
    sessions = relationship(
        "SessionTokenModel",
        back_populates="identity",
        cascade="all, delete-orphan"
    )


class SessionTokenModel(Base):
    """Session Token database model"""
    __tablename__ = "session_tokens"
    
    token = Column(String, primary_key=True, index=True)  # UUID
    identity_id = Column(
        String,
        ForeignKey("identities.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Relationships
    identity = relationship("IdentityModel", back_populates="sessions")
