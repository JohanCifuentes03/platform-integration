"""
Tenant Model

SQLAlchemy model for Tenant.
"""
from sqlalchemy import Column, String, DateTime, Boolean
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
