"""
Account Model

SQLAlchemy model for Account (Google User).
"""
from sqlalchemy import Column, String, DateTime, UniqueConstraint, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from workspace_platform.shared.database import Base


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
