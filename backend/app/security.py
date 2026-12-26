import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .config import jwt_options, phone_keys

hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1, type=Type.ID)
DUMMY_HASH = hasher.hash(secrets.token_hex(32))
ISSUER = "bookcycle"


def verify_password(stored, supplied):
    try:
        return hasher.verify(stored, supplied)
    except (InvalidHashError, VerificationError):
        return False


def protect_phone(phone):
    enc, mac = phone_keys()
    nonce = secrets.token_bytes(12)
    raw = phone.encode()
    encrypted = nonce + AESGCM(enc).encrypt(nonce, raw, None)
    return encrypted, hmac.digest(mac, raw, hashlib.sha256).hex(), phone[-4:]


def read_phone(cipher, fingerprint):
    enc, mac = phone_keys()
    data = bytes(cipher)
    raw = AESGCM(enc).decrypt(data[:12], data[12:], None)
    if not hmac.compare_digest(hmac.digest(mac, raw, hashlib.sha256).hex(), fingerprint):
        raise ValueError("phone fingerprint mismatch")
    return raw.decode()


def issue_token(user_id):
    secret, minutes = jwt_options()
    now = datetime.now(timezone.utc)
    token = jwt.encode({
        "sub": str(user_id), "jti": secrets.token_hex(16), "iss": ISSUER,
        "iat": now, "exp": now + timedelta(minutes=minutes),
    }, secret, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer", "expires_in": minutes * 60}


def decode_token(token):
    secret, _ = jwt_options()
    return jwt.decode(token, secret, algorithms=["HS256"], issuer=ISSUER,
                      options={"require": ["exp", "iat", "sub", "jti", "iss"]})
