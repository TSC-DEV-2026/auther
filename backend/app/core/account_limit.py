"""Limite por conta (além do slowapi por IP). Por processo."""

from __future__ import annotations

import time
from collections import defaultdict, deque

from app.core.exceptions import AppError

_WINDOW = 60.0
_LIMIT = 10
_hits: dict[str, deque[float]] = defaultdict(deque)


def check_account_limit(kind: str, identifier: str) -> None:
    key = f"{kind}:{identifier.strip().lower()}"
    now = time.monotonic()
    bucket = _hits[key]
    while bucket and now - bucket[0] > _WINDOW:
        bucket.popleft()
    if len(bucket) >= _LIMIT:
        raise AppError(429, "Muitas tentativas. Aguarde um minuto.")
    bucket.append(now)
