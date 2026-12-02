from datetime import datetime, timezone

from sqlalchemy.orm import Session as DbSession

from app.models.session import Session


class SessionRepository:
    def __init__(self, db: DbSession) -> None:
        self.db = db

    def create(
        self,
        *,
        sid: str,
        person_id: int,
        auth_version: int,
        client: str,
        label: str | None,
        dpop_jkt: str | None,
    ) -> Session:
        row = Session(
            id=sid,
            person_id=person_id,
            auth_version_at_creation=auth_version,
            created_at=datetime.now(timezone.utc),
            revoked_at=None,
            dpop_jkt=dpop_jkt,
            client=client,
            label=label,
        )
        self.db.add(row)
        self.db.flush()
        return row

    def get(self, sid: str) -> Session | None:
        return self.db.query(Session).filter(Session.id == sid).one_or_none()

    def list_by_person(self, person_id: int) -> list[Session]:
        return (
            self.db.query(Session)
            .filter(Session.person_id == person_id)
            .order_by(Session.created_at.desc())
            .all()
        )

    def revoke(self, row: Session) -> None:
        if row.revoked_at is None:
            row.revoked_at = datetime.now(timezone.utc)
            self.db.add(row)
            self.db.flush()

    def revoke_all(self, person_id: int) -> None:
        now = datetime.now(timezone.utc)
        rows = (
            self.db.query(Session)
            .filter(Session.person_id == person_id, Session.revoked_at.is_(None))
            .all()
        )
        for row in rows:
            row.revoked_at = now
            self.db.add(row)
        self.db.flush()

    def is_active(self, sid: str) -> bool:
        row = self.get(sid)
        return row is not None and row.revoked_at is None
