"""Logs estruturados de autenticação e alerta de pico em memória."""

from __future__ import annotations

import logging
import time
from collections import deque

logger = logging.getLogger("auther.auth")

_WINDOW = 300.0
_REUSE_ALERT = 5
_CSRF_ALERT = 20
_reuse_hits: deque[float] = deque()
_csrf_hits: deque[float] = deque()


def _prune(bucket: deque[float], now: float) -> None:
    while bucket and now - bucket[0] > _WINDOW:
        bucket.popleft()


def _maybe_alert(kind: str, bucket: deque[float], limit: int, now: float) -> None:
    _prune(bucket, now)
    if len(bucket) >= limit:
        logger.critical(
            "event=auth_abuse_alert kind=%s count=%s window_seconds=%s",
            kind,
            len(bucket),
            int(_WINDOW),
        )
        bucket.clear()


def log_auth_version_bump(*, person_id: int, reason: str, sid: str | None = None) -> None:
    logger.info(
        "event=auth_version_bump person_id=%s reason=%s sid=%s",
        person_id,
        reason,
        sid or "-",
    )


def log_refresh_reuse(*, person_id: int, sid: str | None = None) -> None:
    now = time.monotonic()
    _reuse_hits.append(now)
    logger.warning("event=refresh_reuse person_id=%s sid=%s", person_id, sid or "-")
    _maybe_alert("refresh_reuse", _reuse_hits, _REUSE_ALERT, now)


def log_csrf_rejected(*, path: str = "-") -> None:
    now = time.monotonic()
    _csrf_hits.append(now)
    logger.warning("event=csrf_rejected path=%s", path)
    _maybe_alert("csrf_rejected", _csrf_hits, _CSRF_ALERT, now)


def log_sid_revoked(*, person_id: int, sid: str, reason: str) -> None:
    logger.info("event=sid_revoked person_id=%s sid=%s reason=%s", person_id, sid, reason)


def log_sid_rejected(*, person_id: int | None, sid: str | None) -> None:
    logger.info("event=sid_rejected person_id=%s sid=%s", person_id or "-", sid or "-")


def log_dpop_rejected(*, reason: str) -> None:
    logger.warning("event=dpop_rejected reason=%s", reason)
