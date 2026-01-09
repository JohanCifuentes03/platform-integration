from db.database import init_db, get_db
from db.models import Identity
import uuid
from auth.encryption import encrypt_token, decrypt_token
import os

# Set dummy key for testing
os.environ["ENCRYPTION_KEY"] = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="

def test_foundation():
    print("Initializing database...")
    init_db()
    print("Database initialized.")

    db = next(get_db())
    
    # Create an identity
    user_email = "test@example.com"
    tenant_id = "tenant-1"
    
    print(f"Creating identity for {user_email}...")
    identity = Identity(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        user_email=user_email,
        access_token=encrypt_token("access-123"),
        refresh_token=encrypt_token("refresh-123")
    )
    db.add(identity)
    db.commit()
    
    # Query it back
    print("Querying identity...")
    saved = db.query(Identity).filter_by(user_email=user_email).first()
    assert saved is not None
    assert saved.tenant_id == tenant_id
    
    # Check encryption
    decrypted_access = decrypt_token(saved.access_token)
    assert decrypted_access == "access-123"
    print(f"Decrypted access token: {decrypted_access}")
    
    print("Foundation verification passed!")

if __name__ == "__main__":
    test_foundation()
