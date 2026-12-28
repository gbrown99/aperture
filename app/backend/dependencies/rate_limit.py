import time
from collections import defaultdict, deque
from dataclasses import dataclass
from threading import Lock

from fastapi import Request

from errors.exceptions import RateLimitError


@dataclass(frozen=True)
class RateLimitRule:
    limit: int
    window_seconds: int


class InMemoryRateLimiter:
    """Counts attempts in memory, so it only works while there's one server process."""

    def __init__(self):
        self._hits = defaultdict(deque)
        self._lock = Lock()

    def hit(self, key: str, rule: RateLimitRule) -> bool:
        now = time.monotonic()
        window_start = now - rule.window_seconds

        with self._lock:
            hits = self._hits[key]

            while hits and hits[0] <= window_start:
                hits.popleft()

            if len(hits) >= rule.limit:
                return False

            hits.append(now)
            return True

    def undo(self, key: str) -> None:
        """Take back the latest hit."""
        with self._lock:
            if self._hits[key]:
                self._hits[key].pop()

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def clear_key(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)


_limiter = InMemoryRateLimiter()

# A whole class can share one address, so these have to leave room for everyone signing
# in when results come out. The limits per email below do the close work.
_AUTH_IP_RULES = {
    "register": RateLimitRule(limit=60, window_seconds=10 * 60),
    "login": RateLimitRule(limit=60, window_seconds=5 * 60),  # only wrong passwords count
    "refresh": RateLimitRule(limit=600, window_seconds=5 * 60),
    "password_reset_request": RateLimitRule(limit=60, window_seconds=15 * 60),
    "password_reset_confirm": RateLimitRule(limit=60, window_seconds=15 * 60),
}
_LOGIN_EMAIL_RULE = RateLimitRule(limit=5, window_seconds=5 * 60)
_PASSWORD_RESET_EMAIL_RULE = RateLimitRule(limit=3, window_seconds=60 * 60)
_AUTH_EMAIL_RULES = {
    "login": _LOGIN_EMAIL_RULE,
    "password_reset_request": _PASSWORD_RESET_EMAIL_RULE,
}


def enforce_auth_rate_limit(
    request: Request,
    action: str,
    email: str | None = None,
) -> None:
    ip_address = _client_ip(request)
    ip_rule = _AUTH_IP_RULES[action]

    if not _limiter.hit(f"auth:{action}:ip:{ip_address}", ip_rule):
        raise RateLimitError()

    email_rule = _AUTH_EMAIL_RULES.get(action)

    if email and email_rule:
        normalized_email = email.strip().lower()

        if not _limiter.hit(
            f"auth:{action}:email:{normalized_email}",
            email_rule,
        ):
            raise RateLimitError()


def forgive_login(request: Request, email: str) -> None:
    """The password was right, so this sign-in doesn't count towards the limits."""
    _limiter.undo(f"auth:login:ip:{_client_ip(request)}")
    clear_login_rate_limit(email)


def _client_ip(request: Request) -> str:
    if request.client and request.client.host:
        return request.client.host

    return "unknown"


def reset_auth_rate_limiter() -> None:
    _limiter.reset()


def clear_login_rate_limit(email: str) -> None:
    normalized_email = email.strip().lower()
    _limiter.clear_key(f"auth:login:email:{normalized_email}")
