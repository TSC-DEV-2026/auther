import secrets

from starlette.requests import Request
from starlette.responses import JSONResponse

from app.api.cookies import fresh_csrf_headers
from app.core.auth_events import log_csrf_rejected
from app.core.config import settings
from app.core.security import csrf_cookie


def _same(left: str, right: str) -> bool:
    if len(left) != len(right):
        return False
    return secrets.compare_digest(left, right)


def _needs_csrf(request: Request) -> bool:
    if request.method not in ("POST", "PUT", "DELETE"):
        return False
    path = request.url.path
    if not path.startswith("/api/v1"):
        return False
    return not path.startswith("/api/v1/internal")


def _csrf_prefix() -> bytes:
    return f"{csrf_cookie()}=".encode("ascii")


class CsrfMiddleware:
    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request = Request(scope)
        needs = _needs_csrf(request)
        if needs:
            cookie = request.cookies.get(csrf_cookie())
            header = request.headers.get("x-csrf-token")
            if not cookie or not header or not _same(cookie, header):
                log_csrf_rejected(path=request.url.path)
                response = JSONResponse(
                    status_code=403,
                    content={"data": None, "error": {"message": "CSRF inválido"}},
                )
                await response(scope, receive, send)
                return

        status_holder = {"code": 200}

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status_holder["code"] = message.get("status", 200)
                headers = list(message.get("headers") or [])
                if csrf_cookie() not in request.cookies:
                    prefix = _csrf_prefix()
                    already = any(key.lower() == b"set-cookie" and value.startswith(prefix) for key, value in headers)
                    if not already:
                        headers.extend(fresh_csrf_headers())
                elif needs and 200 <= status_holder["code"] < 400:
                    rotated = fresh_csrf_headers()
                    headers.extend(rotated)
                message["headers"] = headers
            await send(message)

        await self.app(scope, receive, send_wrapper)


class SecurityHeadersMiddleware:
    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers") or [])
                extra = [
                    (b"x-content-type-options", b"nosniff"),
                    (b"x-frame-options", b"DENY"),
                    (b"referrer-policy", b"strict-origin-when-cross-origin"),
                ]
                if settings.COOKIE_SECURE:
                    extra.append((b"strict-transport-security", b"max-age=31536000; includeSubDomains"))
                headers.extend(extra)
                message["headers"] = headers
            await send(message)

        await self.app(scope, receive, send_wrapper)
