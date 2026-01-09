"""
Encryption Service

Token encryption/decryption using Fernet.
"""
from cryptography.fernet import Fernet
import os


class EncryptionService:
    """Service for encrypting and decrypting sensitive data"""
    
    def __init__(self):
        encryption_key = os.getenv("ENCRYPTION_KEY")
        if not encryption_key:
            raise ValueError("ENCRYPTION_KEY environment variable not set")
        
        self.fernet = Fernet(encryption_key.encode())
    
    def encrypt(self, data: str) -> str:
        """Encrypt a string"""
        return self.fernet.encrypt(data.encode()).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt a string"""
        return self.fernet.decrypt(encrypted_data.encode()).decode()


# Global instance
_encryption_service = None


def get_encryption_service() -> EncryptionService:
    """Get singleton encryption service"""
    global _encryption_service
    if _encryption_service is None:
        _encryption_service = EncryptionService()
    return _encryption_service
