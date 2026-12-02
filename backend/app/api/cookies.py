from starlette.responses import JSONResponse, Response

from app.core.config import settings
from app.core.security import access_cookie, csrf_cookie, new_secret, refresh_cookie
from app.services.auth_service import SessionTokens

_LEGACY = (
    ("access_token", "/"),
    ("refresh_token", "/api/v1/auth"),
    ("csrf_token", "/"),
)


def _access_age() -> int:
    return settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60


def _refresh_age() -> int:
    return settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60


def drop_legacy_cookies(response: Response) -> None:
    secure = settings.COOKIE_SECURE
    for name, path in _LEGACY:
        response.delete_cookie(name, path=path, secure=secure, samesite="lax")


def set_csrf_cookie(response: Response, value: str) -> None:
    response.set_cookie(
        csrf_cookie(),
        value,
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/",
        max_age=_refresh_age(),
    )


def set_auth_cookies(response: Response, session: SessionTokens) -> None:
    secure = settings.COOKIE_SECURE
    response.set_cookie(
        access_cookie(),
        session.access_token,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
        max_age=_access_age(),
    )
    response.set_cookie(
        refresh_cookie(),
        session.refresh_token,
        httponly=True,
        secure=secure,
        samesite="strict",
        path="/api/v1/auth",
        max_age=_refresh_age(),
    )
    set_csrf_cookie(response, session.csrf_token)
    drop_legacy_cookies(response)


def clear_auth_cookies(response: Response) -> None:
    secure = settings.COOKIE_SECURE
    response.delete_cookie(access_cookie(), path="/", secure=secure, samesite="lax")
    response.delete_cookie(refresh_cookie(), path="/api/v1/auth", secure=secure, samesite="strict")
    response.delete_cookie(csrf_cookie(), path="/", secure=secure, samesite=settings.COOKIE_SAMESITE)
    drop_legacy_cookies(response)


def fresh_csrf_headers() -> list[tuple[bytes, bytes]]:
    response = JSONResponse(content={})
    value = new_secret()
    set_csrf_cookie(response, value)
    drop_legacy_cookies(response)
    headers = [(key, value) for key, value in response.raw_headers if key.lower() == b"set-cookie"]
    headers.append((b"x-csrf-token-new", value.encode("latin-1")))
    return headers


def no_store(response: Response) -> Response:
    response.headers["Cache-Control"] = "no-store"
    return response

