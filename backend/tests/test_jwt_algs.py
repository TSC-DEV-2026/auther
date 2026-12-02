from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings
from app.core.security import EDDSA, HS256, create_access_token, decode_access_token, new_sid


def test_decode_aceita_hs256_quando_flag_ligada(monkeypatch):
    monkeypatch.setattr(settings, "JWT_ACCEPT_HS256", True)
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": 7,
            "auth_version": 1,
            "sid": new_sid(),
            "typ": "access",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=5)).timestamp()),
        },
        settings.JWT_SECRET_KEY,
        algorithm=HS256,
    )
    payload = decode_access_token(token)
    assert payload["sub"] == 7


def test_decode_recusa_hs256_quando_flag_desligada(monkeypatch):
    monkeypatch.setattr(settings, "JWT_ACCEPT_HS256", False)
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": 7,
            "auth_version": 1,
            "sid": new_sid(),
            "typ": "access",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=5)).timestamp()),
        },
        settings.JWT_SECRET_KEY,
        algorithm=HS256,
    )
    try:
        decode_access_token(token)
        raise AssertionError("deveria recusar")
    except Exception:
        pass


def test_emissao_usa_eddsa():
    token = create_access_token(3, 1, new_sid())
    assert jwt.get_unverified_header(token)["alg"] == EDDSA
    assert decode_access_token(token)["sub"] == 3
