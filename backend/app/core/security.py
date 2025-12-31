"""Security utilities for token encryption."""

import base64
import json
from typing import Dict, Any, Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from app.config import get_settings


def _get_fernet() -> Fernet:
    """Get Fernet instance using app encryption key."""
    settings = get_settings()
    
    # Derive a proper key from the encryption key setting
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=b"wheel-tracker-salt",  # In production, use a proper random salt
        iterations=100000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(settings.encryption_key.encode()))
    return Fernet(key)


def encrypt_token(data: Dict[str, Any]) -> str:
    """
    Encrypt token data for secure storage.
    
    Args:
        data: Dict containing token information
        
    Returns:
        Encrypted string
    """
    fernet = _get_fernet()
    json_data = json.dumps(data).encode()
    encrypted = fernet.encrypt(json_data)
    return encrypted.decode()


def decrypt_token(encrypted_data: str) -> Optional[Dict[str, Any]]:
    """
    Decrypt token data.
    
    Args:
        encrypted_data: Encrypted token string
        
    Returns:
        Decrypted dict or None if decryption fails
    """
    try:
        fernet = _get_fernet()
        decrypted = fernet.decrypt(encrypted_data.encode())
        return json.loads(decrypted.decode())
    except Exception:
        return None


def hash_value(value: str) -> str:
    """
    Create a one-way hash of a value.
    
    Useful for storing identifiers that don't need to be decrypted.
    
    Args:
        value: String to hash
        
    Returns:
        Hex string of hash
    """
    import hashlib
    return hashlib.sha256(value.encode()).hexdigest()