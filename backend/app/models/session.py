from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, Integer, String

from app.db.base import Base


class Session(Base):
    __tablename__ = "sessions"

    id = Column(String(64), primary_key=True)
    person_id = Column(BigInteger, ForeignKey("people.id", ondelete="CASCADE"), nullable=False, index=True)
    auth_version_at_creation = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    dpop_jkt = Column(String(128), nullable=True)
    client = Column(String(16), nullable=False, default="web")
    label = Column(String(255), nullable=True)
