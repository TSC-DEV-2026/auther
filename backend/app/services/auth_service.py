import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.core.auth_events import log_auth_version_bump, log_refresh_reuse, log_sid_revoked
from app.core.cpf import normalize_cpf, normalize_email
from app.core.exceptions import AppError
from app.core.redirects import resolve_redirect
from app.core.security import (
    JWTError,
    REUSE_GRACE_SECONDS,
    SET_PASSWORD_MINUTES,
    VERIFY_EMAIL_HOURS,
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    hash_secret,
    new_secret,
    new_sid,
    utcnow,
    validate_password,
    verify_password,
)
from app.models.person import Person
from app.repositories.email_token_repository import EmailTokenRepository
from app.repositories.person_repository import PersonRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.session_repository import SessionRepository
from app.services.email_service import EmailService

logger = logging.getLogger("auther.auth")


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


@dataclass
class SessionTokens:
    access_token: str
    refresh_token: str
    csrf_token: str
    person: Person
    sid: str


class AuthService:
    def __init__(
        self,
        people: PersonRepository,
        refreshes: RefreshTokenRepository,
        tokens: EmailTokenRepository,
        email: EmailService,
        sessions: SessionRepository | None = None,
    ) -> None:
        self.people = people
        self.refreshes = refreshes
        self.tokens = tokens
        self.email = email
        self.sessions = sessions

    def login(self, email: str, password: str, *, client: str = "web", label: str | None = None) -> SessionTokens:
        person = self.people.get_by_email(normalize_email(email))
        if person is None or not person.password_hash or not verify_password(password, person.password_hash):
            logger.info("login recusado")
            raise AppError(401, "E-mail ou senha inválidos")
        if not person.is_active:
            logger.info("login recusado person_id=%s inativa", person.id)
            raise AppError(403, "Pessoa inativa")
        if not person.is_platform_admin:
            logger.info("login recusado person_id=%s sem permissão de admin", person.id)
            raise AppError(403, "Sem permissão")
        logger.info("login aceito person_id=%s", person.id)
        return self.issue_session(person, client=client, label=label)

    def verify_for_system(self, cpf: str, password: str) -> Person:
        person = self.people.get_by_cpf(normalize_cpf(cpf))
        if person is None or not person.password_hash or not verify_password(password, person.password_hash):
            logger.info("verify recusado")
            raise AppError(401, "CPF ou senha inválidos")
        if not person.is_active:
            logger.info("verify recusado person_id=%s inativa", person.id)
            raise AppError(403, "Pessoa inativa")
        return person

    def refresh(self, raw_refresh: str, *, client: str = "web", label: str | None = None) -> SessionTokens:
        try:
            payload = decode_refresh_token(raw_refresh)
            person_id = int(payload["sub"])
            token_auth_version = int(payload["auth_version"])
            sid = str(payload.get("sid") or "")
        except (JWTError, KeyError, TypeError, ValueError):
            raise AppError(401, "Não autenticado") from None
        row = self.refreshes.get_by_hash(hash_secret(raw_refresh))
        if row is not None and row.revoked:
            self._reject_reused(row, sid=sid or getattr(row, "session_id", None))
        if (
            row is None
            or row.expires_at <= utcnow()
            or row.person_id != person_id
            or row.auth_version != token_auth_version
        ):
            raise AppError(401, "Não autenticado")
        if sid and self.sessions is not None and not self.sessions.is_active(sid):
            self.refreshes.revoke(row)
            raise AppError(401, "Não autenticado")
        person = self.people.get_by_id(row.person_id)
        if person is None or not person.is_active or person.auth_version != row.auth_version:
            self.refreshes.revoke(row)
            raise AppError(401, "Não autenticado")
        if not person.is_platform_admin:
            self.refreshes.revoke(row)
            raise AppError(403, "Sem permissão")
        self.refreshes.revoke(row)
        return self.issue_session(
            person,
            client=client,
            label=label,
            sid=sid or None,
            dpop_jkt=self._session_jkt(sid) if sid else None,
        )

    def logout(self, person: Person | None, sid: str | None = None) -> None:
        if person is None:
            return
        if sid and self.sessions is not None:
            row = self.sessions.get(sid)
            if row is not None and row.person_id == person.id:
                self.sessions.revoke(row)
                self.refreshes.revoke_session(sid)
                log_sid_revoked(person_id=person.id, sid=sid, reason="logout")
                logger.info("logout person_id=%s sid=%s", person.id, sid)
                return
        self.logout_all(person)

    def logout_all(self, person: Person) -> None:
        self._cut_sessions(person, reason="logout_all")
        self.people.save(person)
        logger.info("logout_all person_id=%s", person.id)

    def list_sessions(self, person: Person, current_sid: str | None) -> list[dict]:
        if self.sessions is None:
            return []
        rows = self.sessions.list_by_person(person.id)
        return [
            {
                "id": row.id,
                "client": row.client,
                "created_at": row.created_at,
                "revoked": row.revoked_at is not None,
                "current": row.id == current_sid,
                "label": row.label,
            }
            for row in rows
            if row.revoked_at is None
        ]

    def forgot(self, email: str, redirect_url: str) -> None:
        origin = resolve_redirect(redirect_url)
        person = self.people.get_by_email(normalize_email(email))
        if person is None or not person.is_active:
            return
        raw = self._issue_token(person.id, "set_password", minutes=SET_PASSWORD_MINUTES)
        try:
            self.email.send_reset(person.email, f"{origin}/reset-password?token={raw}")
        except Exception:
            logger.exception("falha ao enviar e-mail de redefinição")

    def reset_password(self, token: str, new_password: str) -> None:
        validate_password(new_password)
        row = self.tokens.get_valid(hash_secret(token), "set_password")
        if row is None:
            raise AppError(400, "Token inválido")
        person = self.people.get_by_id(row.person_id)
        if person is None or not person.is_active:
            raise AppError(400, "Token inválido")
        had_password = bool(person.password_hash)
        person.password_hash = hash_password(new_password)
        if had_password:
            self._cut_sessions(person, reason="reset_password")
        self.people.save(person)
        self.tokens.consume(row)

    def change_password(self, person: Person, current_password: str, new_password: str) -> None:
        validate_password(new_password)
        if not person.password_hash or not verify_password(current_password, person.password_hash):
            raise AppError(400, "Senha atual inválida")
        person.password_hash = hash_password(new_password)
        self._cut_sessions(person, reason="change_password")
        self.people.save(person)

    def change_for_system(self, person_id: int, current_password: str, new_password: str) -> None:
        person = self.people.get_by_id(person_id)
        if person is None:
            raise AppError(404, "Pessoa não encontrada")
        if not person.is_active:
            raise AppError(403, "Pessoa inativa")
        self.change_password(person, current_password, new_password)

    def verify_email(self, token: str) -> None:
        row = self.tokens.get_valid(hash_secret(token), "verify_email")
        if row is None:
            raise AppError(400, "Token inválido")
        person = self.people.get_by_id(row.person_id)
        if person is None:
            raise AppError(400, "Token inválido")
        person.email_verified = True
        self.people.save(person)
        self.tokens.consume(row)

    def resend_verification(self, email: str, redirect_url: str) -> None:
        origin = resolve_redirect(redirect_url)
        person = self.people.get_by_email(normalize_email(email))
        if person is None or person.email_verified or not person.is_active:
            return
        raw = self._issue_token(person.id, "verify_email", minutes=VERIFY_EMAIL_HOURS * 60)
        try:
            self.email.send_verification(person.email, f"{origin}/verify-email/confirm?token={raw}")
        except Exception:
            logger.exception("falha ao reenviar verificação")

    def issue_session(
        self,
        person: Person,
        *,
        client: str = "web",
        label: str | None = None,
        sid: str | None = None,
        dpop_jkt: str | None = None,
    ) -> SessionTokens:
        sid = sid or new_sid()
        if self.sessions is not None:
            existing = self.sessions.get(sid)
            if existing is None:
                self.sessions.create(
                    sid=sid,
                    person_id=person.id,
                    auth_version=person.auth_version,
                    client=client,
                    label=label,
                    dpop_jkt=dpop_jkt,
                )
            elif existing.revoked_at is not None:
                sid = new_sid()
                self.sessions.create(
                    sid=sid,
                    person_id=person.id,
                    auth_version=person.auth_version,
                    client=client,
                    label=label,
                    dpop_jkt=dpop_jkt,
                )
            else:
                dpop_jkt = existing.dpop_jkt or dpop_jkt
        access = create_access_token(person.id, person.auth_version, sid, dpop_jkt=dpop_jkt)
        raw_refresh, expires_at = create_refresh_token(person.id, person.auth_version, sid)
        self.refreshes.save(
            person_id=person.id,
            token_hash=hash_secret(raw_refresh),
            expires_at=expires_at,
            auth_version=person.auth_version,
            session_id=sid,
        )
        return SessionTokens(
            access_token=access,
            refresh_token=raw_refresh,
            csrf_token=new_secret(),
            person=person,
            sid=sid,
        )

    def _session_jkt(self, sid: str) -> str | None:
        if self.sessions is None:
            return None
        row = self.sessions.get(sid)
        return None if row is None else row.dpop_jkt

    def _reject_reused(self, row, *, sid: str | None = None) -> None:
        revoked_at = getattr(row, "revoked_at", None)
        if revoked_at is not None and utcnow() - _as_utc(revoked_at) < timedelta(seconds=REUSE_GRACE_SECONDS):
            raise AppError(401, "Não autenticado")
        log_refresh_reuse(person_id=row.person_id, sid=sid or getattr(row, "session_id", None))
        self.refreshes.revoke_all(row.person_id)
        if self.sessions is not None:
            self.sessions.revoke_all(row.person_id)
        commit = getattr(self.refreshes, "commit", None)
        if callable(commit):
            commit()
        raise AppError(401, "Não autenticado")

    def _cut_sessions(self, person: Person, *, reason: str) -> None:
        person.auth_version += 1
        self.refreshes.revoke_all(person.id)
        if self.sessions is not None:
            self.sessions.revoke_all(person.id)
        log_auth_version_bump(person_id=person.id, reason=reason)

    def _issue_token(self, person_id: int, purpose: str, *, minutes: int) -> str:
        raw = new_secret()
        self.tokens.create(
            person_id=person_id,
            purpose=purpose,
            token_hash=hash_secret(raw),
            expires_at=utcnow() + timedelta(minutes=minutes),
        )
        return raw
