import secrets

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from app.api.dependencies.database import get_db
from app.core.auth_events import log_sid_rejected
from app.core.config import settings
from app.core.exceptions import AppError
from app.core.security import JWTError, access_cookie, decode_access_token
from app.models.person import Person
from app.repositories.person_repository import PersonRepository
from app.repositories.session_repository import SessionRepository


def get_current_admin(request: Request, db: Session = Depends(get_db)) -> Person:
    person = read_person(request, db)
    if person is None:
        raise AppError(401, "Não autenticado")
    if not person.is_active:
        raise AppError(403, "Pessoa inativa")
    if not person.is_platform_admin:
        raise AppError(403, "Sem permissão")
    return person


def read_person(request: Request, db: Session) -> Person | None:
    token = request.cookies.get(access_cookie())
    if not token:
        return None
    try:
        payload = decode_access_token(token)
        person_id = int(payload["sub"])
        token_version = int(payload["auth_version"])
        sid = str(payload.get("sid") or "")
    except (JWTError, KeyError, TypeError, ValueError):
        return None
    person = PersonRepository(db).get_by_id(person_id)
    if person is None or person.auth_version != token_version:
        return None
    if sid:
        if not SessionRepository(db).is_active(sid):
            log_sid_rejected(person_id=person_id, sid=sid)
            return None
        request.state.sid = sid
    return person


def require_api_key(x_api_key: str | None = Header(default=None, alias="X-Api-Key")) -> None:
    expected = settings.AUTHENTICATOR_API_KEY
    if not x_api_key or len(x_api_key) != len(expected) or not secrets.compare_digest(x_api_key, expected):
        raise AppError(401, "Não autenticado")
