from sqlalchemy.orm import Session
from db.models import SessionToken, Identity
from .sql_credential_store import SQLCredentialStore
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

def validate_session_token(db: Session, token: str):
    """
    Validate a session token string.
    Returns: (SessionToken, Identity, Credentials) or (None, None, None)
    """
    if not token:
        return None, None, None
        
    session_token = db.query(SessionToken).filter_by(token=token).first()
    
    if not session_token or not session_token.is_active:
        logger.warning(f"Invalid or active session token: {token[:8]}...")
        return None, None, None
        
    if session_token.expires_at and session_token.expires_at < datetime.utcnow():
        logger.warning(f"Expired session token: {token[:8]}...")
        return None, None, None
        
    identity = db.query(Identity).filter_by(id=session_token.identity_id).first()
    if not identity:
        logger.error(f"Identity not found for token: {token[:8]}...")
        return None, None, None
        
    store = SQLCredentialStore(db)
    credentials = store.load_credential(identity.user_email, identity.tenant_id)
    
    return session_token, identity, credentials
