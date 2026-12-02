import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import jwt
from cryptography.hazmat.primitives import serialization
from jwt.exceptions import InvalidTokenError as JWTError
from passlib.context import CryptContext

from app.core.config import settings
from app.core.exceptions import AppError

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ACCESS_ID = "n7k"
REFRESH_ID = "p3m"
CSRF_ID = "q9c"
REUSE_GRACE_SECONDS = 15
SET_PASSWORD_MINUTES = 60
VERIFY_EMAIL_HOURS = 24
PASSWORD_MIN = 8
PASSWORD_MAX = 72
EDDSA = "EdDSA"
HS256 = "HS256"


def access_cookie() -> str:
    if settings.COOKIE_SECURE:
        return f"__Host-{ACCESS_ID}"
    return ACCESS_ID


def refresh_cookie() -> str:
    if settings.COOKIE_SECURE:
        return f"__Secure-{REFRESH_ID}"
    return REFRESH_ID


def csrf_cookie() -> str:
    if settings.COOKIE_SECURE:
        return f"__Host-{CSRF_ID}"
    return CSRF_ID


def validate_password(password: str) -> None:
    if len(password) < PASSWORD_MIN or len(password) > PASSWORD_MAX:
        raise AppError(400, "A senha deve ter entre 8 e 72 caracteres")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def new_secret() -> str:
    return secrets.token_urlsafe(48)


def new_sid() -> str:
    return secrets.token_urlsafe(18)


def hash_secret(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _pem_text(raw: str) -> bytes:
    return raw.replace("\\n", "\n").encode("ascii")


@lru_cache(maxsize=1)
def _key_pair():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    if settings.JWT_PRIVATE_KEY.strip() and settings.JWT_PUBLIC_KEY.strip():
        private = serialization.load_pem_private_key(_pem_text(settings.JWT_PRIVATE_KEY), password=None)
        public = serialization.load_pem_public_key(_pem_text(settings.JWT_PUBLIC_KEY))
        return private, public
    if settings.is_production:
        raise AppError(500, "JWT_PRIVATE_KEY e JWT_PUBLIC_KEY são obrigatórios")
    private = Ed25519PrivateKey.generate()
    return private, private.public_key()


def _private_key():
    return _key_pair()[0]


def _public_key():
    return _key_pair()[1]


def _encode(payload: dict) -> str:
    headers = {"kid": settings.JWT_KID, "typ": "JWT"}
    return jwt.encode(payload, _private_key(), algorithm=EDDSA, headers=headers)


def _decode(token: str) -> dict:
    try:
        header = jwt.get_unverified_header(token)
    except JWTError as exc:
        raise JWTError("token inválido") from exc
    alg = header.get("alg")
    if alg == "none" or alg is None:
        raise JWTError("alg inválido")
    options = {"require": ["exp", "iat", "sub"], "verify_sub": False}
    if alg == EDDSA:
        return jwt.decode(token, _public_key(), algorithms=[EDDSA], options=options)
    if alg == HS256 and settings.JWT_ACCEPT_HS256:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[HS256], options=options)
    raise JWTError("alg não aceito")


def create_access_token(person_id: int, auth_version: int, sid: str, *, dpop_jkt: str | None = None) -> str:
    now = utcnow()
    payload: dict = {
        "sub": person_id,
        "auth_version": auth_version,
        "sid": sid,
        "typ": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)).timestamp()),
    }
    if dpop_jkt:
        payload["cnf"] = {"jkt": dpop_jkt}
    return _encode(payload)


def decode_access_token(token: str) -> dict:
    payload = _decode(token)
    if payload.get("typ") != "access":
        raise JWTError("typ inválido")
    return payload


def create_refresh_token(person_id: int, auth_version: int, sid: str) -> tuple[str, datetime]:
    now = utcnow()
    expires = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    token = _encode(
        {
            "sub": person_id,
            "auth_version": auth_version,
            "sid": sid,
            "typ": "refresh",
            "jti": new_secret(),
            "iat": int(now.timestamp()),
            "exp": int(expires.timestamp()),
        }
    )
    return token, expires


def decode_refresh_token(token: str) -> dict:
    payload = _decode(token)
    if payload.get("typ") != "refresh" or not payload.get("jti"):
        raise JWTError("typ inválido")
    return payload


__all__ = ["JWTError"]
