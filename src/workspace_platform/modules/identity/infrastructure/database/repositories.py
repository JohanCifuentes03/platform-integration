"""
Identity Repositories

Data access layer for Identity module.
"""
from typing import Optional, List
from sqlalchemy.orm import Session
from uuid import UUID
import json
from datetime import datetime

from workspace_platform.modules.identity.domain.entities import Tenant, Identity, Session as SessionEntity
from workspace_platform.modules.identity.infrastructure.database.models import (
    TenantModel,
    IdentityModel,
    SessionTokenModel
)
from workspace_platform.shared.services import get_encryption_service


class TenantRepository:
    """Repository for Tenant operations"""
    
    def __init__(self, db: Session):
        self.db = db
        self.encryption = get_encryption_service()
    
    def get_by_name(self, name: str) -> Optional[Tenant]:
        """Get tenant by name"""
        model = self.db.query(TenantModel).filter_by(name=name).first()
        return self._to_entity(model) if model else None
    
    def get_by_id(self, tenant_id: str) -> Optional[Tenant]:
        """Get tenant by ID"""
        model = self.db.query(TenantModel).filter_by(id=tenant_id).first()
        return self._to_entity(model) if model else None
    
    def create(self, tenant: Tenant) -> Tenant:
        """Create new tenant"""
        model = TenantModel(
            id=str(tenant.id),
            name=tenant.name,
            created_at=tenant.created_at,
            is_active=tenant.is_active
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._to_entity(model)
    
    def _to_entity(self, model: TenantModel) -> Tenant:
        """Convert model to entity"""
        return Tenant(
            id=UUID(model.id),
            name=model.name,
            created_at=model.created_at,
            is_active=model.is_active
        )


class IdentityRepository:
    """Repository for Identity operations"""
    
    def __init__(self, db: Session):
        self.db = db
        self.encryption = get_encryption_service()
    
    def get_by_id(self, identity_id: str) -> Optional[Identity]:
        """Get identity by ID"""
        model = self.db.query(IdentityModel).filter_by(id=identity_id).first()
        return self._to_entity(model) if model else None
    
    def get_by_tenant(self, tenant_id: str) -> List[Identity]:
        """Get all identities for a tenant"""
        models = self.db.query(IdentityModel).filter_by(tenant_id=tenant_id).all()
        return [self._to_entity(m) for m in models]
    
    def get_by_email(self, tenant_id: str, email: str) -> Optional[Identity]:
        """Get identity by tenant and email"""
        model = self.db.query(IdentityModel).filter_by(
            tenant_id=tenant_id,
            user_email=email
        ).first()
        return self._to_entity(model) if model else None
    
    def create(self, identity: Identity) -> Identity:
        """Create new identity"""
        model = IdentityModel(
            id=str(identity.id),
            tenant_id=str(identity.tenant_id),
            user_email=identity.user_email,
            access_token=self.encryption.encrypt(identity.access_token) if identity.access_token else None,
            refresh_token=self.encryption.encrypt(identity.refresh_token) if identity.refresh_token else None,
            token_uri=identity.token_uri,
            client_id=identity.client_id,
            client_secret=identity.client_secret,
            scopes=json.dumps(identity.scopes) if identity.scopes else None,
            expiry=identity.expiry,
            created_at=identity.created_at or datetime.utcnow(),
            updated_at=identity.updated_at or datetime.utcnow()
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._to_entity(model)
    
    def update(self, identity: Identity) -> Identity:
        """Update existing identity"""
        model = self.db.query(IdentityModel).filter_by(id=str(identity.id)).first()
        if not model:
            raise ValueError(f"Identity {identity.id} not found")
        
        model.access_token = self.encryption.encrypt(identity.access_token) if identity.access_token else None
        model.refresh_token = self.encryption.encrypt(identity.refresh_token) if identity.refresh_token else None
        model.token_uri = identity.token_uri
        model.client_id = identity.client_id
        model.client_secret = identity.client_secret
        model.scopes = json.dumps(identity.scopes) if identity.scopes else None
        model.expiry = identity.expiry
        model.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(model)
        return self._to_entity(model)
    
    def _to_entity(self, model: IdentityModel) -> Identity:
        """Convert model to entity"""
        return Identity(
            id=UUID(model.id),
            tenant_id=UUID(model.tenant_id),
            user_email=model.user_email,
            access_token=self.encryption.decrypt(model.access_token) if model.access_token else None,
            refresh_token=self.encryption.decrypt(model.refresh_token) if model.refresh_token else None,
            token_uri=model.token_uri,
            client_id=model.client_id,
            client_secret=model.client_secret,
            scopes=json.loads(model.scopes) if model.scopes else None,
            expiry=model.expiry,
            created_at=model.created_at,
            updated_at=model.updated_at
        )


class SessionRepository:
    """Repository for Session operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_by_token(self, token: str) -> Optional[SessionEntity]:
        """Get session by token"""
        model = self.db.query(SessionTokenModel).filter_by(token=token).first()
        return self._to_entity(model) if model else None
    
    def get_by_identity(self, identity_id: str) -> List[SessionEntity]:
        """Get all sessions for an identity"""
        models = self.db.query(SessionTokenModel).filter_by(identity_id=identity_id).all()
        return [self._to_entity(m) for m in models]
    
    def create(self, session: SessionEntity) -> SessionEntity:
        """Create new session"""
        model = SessionTokenModel(
            token=session.token,
            identity_id=str(session.identity_id),
            created_at=session.created_at,
            expires_at=session.expires_at,
            is_active=session.is_active
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._to_entity(model)
    
    def revoke(self, token: str) -> bool:
        """Revoke a session"""
        model = self.db.query(SessionTokenModel).filter_by(token=token).first()
        if not model:
            return False
        
        model.is_active = False
        self.db.commit()
        return True
    
    def _to_entity(self, model: SessionTokenModel) -> SessionEntity:
        """Convert model to entity"""
        return SessionEntity(
            token=model.token,
            identity_id=UUID(model.identity_id),
            created_at=model.created_at,
            expires_at=model.expires_at,
            is_active=model.is_active
        )
