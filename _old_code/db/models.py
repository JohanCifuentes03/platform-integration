from sqlalchemy import Column, String, DateTime, Boolean, UniqueConstraint, Text
from datetime import datetime
from .database import Base

class Identity(Base):
    __tablename__ = "identities"

    id = Column(String, primary_key=True, index=True) # UUID
    tenant_id = Column(String, index=True, nullable=False)
    user_email = Column(String, index=True, nullable=False)
    
    # Encrypted fields
    access_token = Column(Text, nullable=True) # Encrypted
    refresh_token = Column(Text, nullable=True) # Encrypted
    token_uri = Column(String, nullable=True)
    client_id = Column(String, nullable=True)
    client_secret = Column(String, nullable=True)
    scopes = Column(Text, nullable=True) # JSON list of scopes
    expiry = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Multi-tenancy constraint: Email must be unique PER TENANT
    __table_args__ = (
        UniqueConstraint('tenant_id', 'user_email', name='uix_tenant_user_email'),
    )

class SessionToken(Base):
    __tablename__ = "session_tokens"
    
    token = Column(String, primary_key=True, index=True) # UUID
    identity_id = Column(String, index=True, nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
