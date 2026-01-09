import json
from sqlalchemy.orm import Session
from google.oauth2.credentials import Credentials
from db.models import Identity
from .encryption import encrypt_token, decrypt_token
import uuid
import logging

logger = logging.getLogger(__name__)

class SQLCredentialStore:
    def __init__(self, db_session: Session):
        self.db = db_session

    def store_credential(self, user_email: str, credentials: Credentials, tenant_id: str = None) -> bool:
        """
        Store or update credentials for a user (identity).
        If identity exists (by tenant_id + email), update it.
        If not, create new identity.
        """
        try:
            # Check for existing identity
            query = self.db.query(Identity).filter(Identity.user_email == user_email)
            if tenant_id:
                query = query.filter(Identity.tenant_id == tenant_id)
            
            identity = query.first()

            if identity:
                # Update existing identity
                logger.info(f"Updating credentials for {user_email} (tenant: {tenant_id})")
                identity.access_token = encrypt_token(credentials.token)
                identity.refresh_token = encrypt_token(credentials.refresh_token) if credentials.refresh_token else identity.refresh_token
                identity.token_uri = credentials.token_uri
                identity.client_id = credentials.client_id
                identity.client_secret = credentials.client_secret
                identity.scopes = json.dumps(credentials.scopes) if credentials.scopes else identity.scopes
                identity.expiry = credentials.expiry
            else:
                # Create new identity
                if not tenant_id:
                    logger.error(f"Cannot create new identity for {user_email} without tenant_id")
                    return False
                
                logger.info(f"Creating new identity for {user_email} (tenant: {tenant_id})")
                identity = Identity(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    user_email=user_email,
                    access_token=encrypt_token(credentials.token),
                    refresh_token=encrypt_token(credentials.refresh_token) if credentials.refresh_token else None,
                    token_uri=credentials.token_uri,
                    client_id=credentials.client_id,
                    client_secret=credentials.client_secret,
                    scopes=json.dumps(credentials.scopes) if credentials.scopes else None,
                    expiry=credentials.expiry
                )
                self.db.add(identity)
            
            self.db.commit()
            return True
            
        except Exception as e:
            logger.error(f"Failed to store credentials: {e}")
            self.db.rollback()
            return False

    def load_credential(self, user_email: str, tenant_id: str) -> Credentials:
        """Load credentials for a specific tenant user."""
        try:
            identity = self.db.query(Identity).filter(
                Identity.user_email == user_email,
                Identity.tenant_id == tenant_id
            ).first()

            if not identity:
                logger.warning(f"No identity found for {user_email} in tenant {tenant_id}")
                return None

            # Decrypt tokens
            token = decrypt_token(identity.access_token)
            refresh_token = decrypt_token(identity.refresh_token)
            
            if not token:
                logger.error("Failed to decrypt access token")
                return None

            creds = Credentials(
                token=token,
                refresh_token=refresh_token,
                token_uri=identity.token_uri,
                client_id=identity.client_id,
                client_secret=identity.client_secret,
                scopes=json.loads(identity.scopes) if identity.scopes else None,
                expiry=identity.expiry
            )
            return creds

        except Exception as e:
            logger.error(f"Failed to load credentials: {e}")
            return None
