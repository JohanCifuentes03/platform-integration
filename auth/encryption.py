from cryptography.fernet import Fernet
import os
import base64
import logging

logger = logging.getLogger(__name__)

def get_encryption_key() -> bytes:
    """Retrieve encryption key from environment or generate a temporary one."""
    key = os.getenv("ENCRYPTION_KEY")
    if not key:
        logger.warning("No ENCRYPTION_KEY set. Using temporary key (data will be lost on restart).")
        return Fernet.generate_key()
    try:
        # Validate key format
        return base64.urlsafe_b64decode(key) if len(key) > 40 else key.encode()
    except Exception:
         return key.encode()

def encrypt_token(token: str) -> str:
    """Encrypt a token string."""
    if not token:
        return None
    key = get_encryption_key()
    f = Fernet(key)
    return f.encrypt(token.encode()).decode()

def decrypt_token(encrypted_token: str) -> str:
    """Decrypt a token string."""
    if not encrypted_token:
        return None
    key = get_encryption_key()
    f = Fernet(key)
    return f.decrypt(encrypted_token.encode()).decode()
