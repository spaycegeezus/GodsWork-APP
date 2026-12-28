# utils/security.py
import os, hashlib, logging
from base64 import urlsafe_b64encode
import bcrypt
from cryptography.fernet import Fernet, InvalidToken

_log = logging.getLogger("gods.security")

_LEGACY_SECRET = "my-ultimate-secret"     # what old records were encrypted with
_LEGACY_PEPPER = "default_pepper"

_APP_SECRET = os.environ.get("GODS_APP_SECRET")
if not _APP_SECRET:
    _log.critical(
        "GODS_APP_SECRET not set — falling back to public legacy default. "
        "Set this before deployment: "
        "python -c 'import secrets; print(secrets.token_urlsafe(48))'"
    )
    _APP_SECRET = _LEGACY_SECRET

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def _derive_key(secret: str, username: str, pepper: str) -> bytes:
    material = f"{secret}:{username}:{pepper}".encode()
    return urlsafe_b64encode(hashlib.sha256(material).digest())

def _decrypt_with(secret, pepper, encrypted_hash, username):
    return Fernet(_derive_key(secret, username, pepper)).decrypt(
        encrypted_hash.encode()
    ).decode()

def encrypt_hash(bcrypt_hash: str, username: str, pepper: str) -> str:
    return Fernet(_derive_key(_APP_SECRET, username, pepper)).encrypt(
        bcrypt_hash.encode()
    ).decode()

def decrypt_hash(encrypted_hash: str, username: str, pepper: str) -> str:
    # Try current secret first
    try:
        return _decrypt_with(_APP_SECRET, pepper, encrypted_hash, username)
    except (InvalidToken, ValueError):
        pass
    # Fall back to legacy combo for pre-migration records
    try:
        return _decrypt_with(_LEGACY_SECRET, _LEGACY_PEPPER,
                             encrypted_hash, username)
    except (InvalidToken, ValueError):
        raise

def verify_password(input_password: str, stored_encrypted_hash: str,
                    username: str, pepper: str) -> bool:
    try:
        bh = decrypt_hash(stored_encrypted_hash, username, pepper)
        return bcrypt.checkpw(input_password.encode(), bh.encode())
    except Exception:
        return False