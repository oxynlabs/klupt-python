from __future__ import annotations

import email.utils
import time
from typing import Any, Dict, Mapping, Optional, Type

__all__ = [
    "KluptError",
    "InvalidRequestError",
    "AuthenticationError",
    "InsufficientCreditsError",
    "PermissionDeniedError",
    "NotFoundError",
    "RateLimitError",
    "ServerError",
    "KluptConnectionError",
    "KluptTimeoutError",
    "KluptWarning",
]


class KluptError(Exception):
    """Every error the client raises.

    ``status`` is the HTTP status (0 when no answer arrived), ``code`` the stable
    ``error.code`` from the API, ``request_id`` the id to quote to support.
    Failed calls are never billed.
    """

    def __init__(
        self,
        message: str,
        *,
        status: int = 0,
        code: str = "internal_error",
        request_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        docs: Optional[str] = None,
        retry_after: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.request_id = request_id
        self.details = details
        self.docs = docs
        #: Seconds from the Retry-After header, when the API sent one.
        self.retry_after = retry_after
        self.headers = headers

    def __repr__(self) -> str:
        return f"{type(self).__name__}(status={self.status}, code={self.code!r}, message={self.message!r}, request_id={self.request_id!r})"


class InvalidRequestError(KluptError):
    """400: invalid parameters or cursor. Fix the request; retrying will not help."""


class AuthenticationError(KluptError):
    """401: missing or invalid API key."""


class InsufficientCreditsError(KluptError):
    """402: out of credits. Buy credits in the dashboard."""


class PermissionDeniedError(KluptError):
    """403: private account, suspended account, IP not allowed, or account not approved yet."""


class NotFoundError(KluptError):
    """404: no such Instagram account or object."""


class RateLimitError(KluptError):
    """429: rate, concurrency or monthly key cap reached. Not billed."""


class ServerError(KluptError):
    """5xx: temporarily unavailable, at capacity, or timed out upstream. Not billed; safe to retry."""


class KluptConnectionError(KluptError):
    """The request never got an answer (DNS, TLS, connection reset...)."""


class KluptTimeoutError(KluptError):
    """The request took longer than the ``timeout`` option."""


class KluptWarning(UserWarning):
    """A safety warning from the API (``meta.warning``) or the client."""


def parse_retry_after(value: Optional[str]) -> Optional[float]:
    """Retry-After in seconds (number or HTTP date)."""
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if parsed is None:
        return None
    return max(0.0, parsed.timestamp() - time.time())


def error_from_response(status: int, body: Any, headers: Mapping[str, str]) -> KluptError:
    err = body.get("error") if isinstance(body, dict) else None
    err = err if isinstance(err, dict) else {}
    code = err.get("code") or ("internal_error" if status >= 500 else "invalid_request")
    message = err.get("message") or f"Klupt API answered HTTP {status}"
    if status == 400:
        cls: Type[KluptError] = InvalidRequestError
    elif status == 401:
        cls = AuthenticationError
    elif status == 402:
        cls = InsufficientCreditsError
    elif status == 403:
        cls = PermissionDeniedError
    elif status == 404:
        cls = NotFoundError
    elif status == 429:
        cls = RateLimitError
    elif status >= 500:
        cls = ServerError
    else:
        cls = KluptError
    return cls(
        message,
        status=status,
        code=code,
        request_id=err.get("request_id") or headers.get("x-request-id"),
        details=err.get("details"),
        docs=err.get("docs"),
        retry_after=parse_retry_after(headers.get("retry-after")),
        headers=headers,
    )
