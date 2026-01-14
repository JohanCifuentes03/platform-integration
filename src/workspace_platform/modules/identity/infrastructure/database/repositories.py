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


# ============================================
# NEW REPOSITORIES FOR INTEGRATION MODEL
# ============================================

from workspace_platform.modules.identity.infrastructure.database.models import (
    AccountModel,
    IntegrationModel,
    IntegrationToolModel
)
from dataclasses import dataclass
from typing import Optional, List


@dataclass
class Account:
    """Account entity (simplified from Identity)"""
    id: UUID
    tenant_id: UUID
    email: str
    created_at: datetime
    updated_at: Optional[datetime] = None


@dataclass
class Integration:
    """Integration entity"""
    id: UUID
    account_id: UUID
    service: str
    mcp_token: str
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_expiry: Optional[datetime] = None
    tools: List[str] = None
    created_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    is_active: bool = True


class AccountRepository:
    """Repository for Account operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_by_id(self, account_id: str) -> Optional[Account]:
        """Get account by ID"""
        model = self.db.query(AccountModel).filter_by(id=account_id).first()
        return self._to_entity(model) if model else None
    
    def get_by_tenant(self, tenant_id: str) -> List[Account]:
        """Get all accounts for a tenant"""
        models = self.db.query(AccountModel).filter_by(tenant_id=tenant_id).all()
        return [self._to_entity(m) for m in models]
    
    def get_by_email(self, tenant_id: str, email: str) -> Optional[Account]:
        """Get account by tenant and email"""
        model = self.db.query(AccountModel).filter_by(
            tenant_id=tenant_id,
            email=email
        ).first()
        return self._to_entity(model) if model else None
    
    def create(self, account: Account) -> Account:
        """Create new account"""
        model = AccountModel(
            id=str(account.id),
            tenant_id=str(account.tenant_id),
            email=account.email,
            created_at=account.created_at or datetime.utcnow(),
            updated_at=account.updated_at or datetime.utcnow()
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._to_entity(model)
    
    def _to_entity(self, model: AccountModel) -> Account:
        """Convert model to entity"""
        return Account(
            id=UUID(model.id),
            tenant_id=UUID(model.tenant_id),
            email=model.email,
            created_at=model.created_at,
            updated_at=model.updated_at
        )


class IntegrationRepository:
    """Repository for Integration operations"""
    
    def __init__(self, db: Session):
        self.db = db
        self.encryption = get_encryption_service()
    
    def get_by_id(self, integration_id: str) -> Optional[Integration]:
        """Get integration by ID"""
        model = self.db.query(IntegrationModel).filter_by(id=integration_id).first()
        return self._to_entity(model) if model else None
    
    def get_by_mcp_token(self, token: str) -> Optional[Integration]:
        """Get integration by MCP token"""
        model = self.db.query(IntegrationModel).filter_by(mcp_token=token).first()
        return self._to_entity(model) if model else None
    
    def get_by_account(self, account_id: str) -> List[Integration]:
        """Get all integrations for an account"""
        models = self.db.query(IntegrationModel).filter_by(account_id=account_id).all()
        return [self._to_entity(m) for m in models]
    
    def get_by_account_and_service(self, account_id: str, service: str) -> Optional[Integration]:
        """Get integration by account and service"""
        model = self.db.query(IntegrationModel).filter_by(
            account_id=account_id,
            service=service
        ).first()
        return self._to_entity(model) if model else None
    
    def create(self, integration: Integration) -> Integration:
        """Create new integration"""
        model = IntegrationModel(
            id=str(integration.id),
            account_id=str(integration.account_id),
            service=integration.service,
            mcp_token=integration.mcp_token,
            access_token=self.encryption.encrypt(integration.access_token) if integration.access_token else None,
            refresh_token=self.encryption.encrypt(integration.refresh_token) if integration.refresh_token else None,
            token_expiry=integration.token_expiry,
            created_at=integration.created_at or datetime.utcnow(),
            expires_at=integration.expires_at,
            is_active=integration.is_active
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        
        # Add tools
        if integration.tools:
            for tool_name in integration.tools:
                tool_model = IntegrationToolModel(
                    integration_id=model.id,
                    tool_name=tool_name
                )
                self.db.add(tool_model)
            self.db.commit()
        
        return self._to_entity(model)
    
    def update_tokens(self, integration_id: str, access_token: str, refresh_token: str, expiry: datetime) -> bool:
        """Update OAuth tokens for an integration"""
        model = self.db.query(IntegrationModel).filter_by(id=integration_id).first()
        if not model:
            return False
        
        model.access_token = self.encryption.encrypt(access_token)
        model.refresh_token = self.encryption.encrypt(refresh_token)
        model.token_expiry = expiry
        self.db.commit()
        return True
    
    def add_tools(self, integration_id: str, tools: List[str]) -> None:
        """Add tools to an integration"""
        for tool_name in tools:
            existing = self.db.query(IntegrationToolModel).filter_by(
                integration_id=integration_id, tool_name=tool_name
            ).first()
            if not existing:
                tool_model = IntegrationToolModel(
                    integration_id=integration_id,
                    tool_name=tool_name
                )
                self.db.add(tool_model)
        self.db.commit()
    
    def get_tools(self, integration_id: str) -> List[str]:
        """Get tools for an integration"""
        tools = self.db.query(IntegrationToolModel).filter_by(integration_id=integration_id).all()
        return [t.tool_name for t in tools]
    
    def revoke(self, integration_id: str) -> bool:
        """Revoke an integration"""
        model = self.db.query(IntegrationModel).filter_by(id=integration_id).first()
        if not model:
            return False
        model.is_active = False
        self.db.commit()
        return True
    
    def _to_entity(self, model: IntegrationModel) -> Integration:
        """Convert model to entity"""
        tools = [t.tool_name for t in model.tools] if model.tools else []
        return Integration(
            id=UUID(model.id),
            account_id=UUID(model.account_id),
            service=model.service,
            mcp_token=model.mcp_token,
            access_token=self.encryption.decrypt(model.access_token) if model.access_token else None,
            refresh_token=self.encryption.decrypt(model.refresh_token) if model.refresh_token else None,
            token_expiry=model.token_expiry,
            tools=tools,
            created_at=model.created_at,
            expires_at=model.expires_at,
            is_active=model.is_active
        )

