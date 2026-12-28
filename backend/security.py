"""Password hashing, login tokens and rate limits."""
import datetime
import hmac
import os
import re
import time
from collections import defaultdict, deque

import bcrypt
import jwt
from bson import ObjectId
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from database import db

TOKEN_DAYS = 7
MIN_SECRET_LENGTH = 32
BCRYPT_MAX_BYTES = 72
BCRYPT_RE = re.compile(r"^\$2[aby]\$\d{2}\$.{53}$")

_bearer = HTTPBearer(auto_error=False)
# Compared against when the account does not exist, so both cases take the same time.
_DUMMY_HASH = bcrypt.hashpw(b"no-such-account", bcrypt.gensalt()).decode()


def jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET", "")
    if len(secret) < MIN_SECRET_LENGTH:
        raise RuntimeError(
            f"JWT_SECRET must be set to at least {MIN_SECRET_LENGTH} characters. "
            'Generate one with: python -c "import secrets; print(secrets.token_urlsafe(48))"'
        )
    return secret


# --- PASSWORDS ---

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode()[:BCRYPT_MAX_BYTES], bcrypt.gensalt()).decode()


def is_hashed(stored: str) -> bool:
    return bool(BCRYPT_RE.match(stored or ""))


def verify_password(password: str, stored: str | None) -> bool:
    """Accepts bcrypt hashes and, until they are upgraded, old plaintext values."""
    if stored and not is_hashed(stored):
        return hmac.compare_digest(password.encode(), stored.encode())
    matches = bcrypt.checkpw(password.encode()[:BCRYPT_MAX_BYTES], (stored or _DUMMY_HASH).encode())
    return matches and stored is not None


# --- LOGIN TOKENS ---

def create_token(user_id: str) -> str:
    now = datetime.datetime.now(datetime.timezone.utc)
    return jwt.encode(
        {"sub": user_id, "iat": now, "exp": now + datetime.timedelta(days=TOKEN_DAYS)},
        jwt_secret(), algorithm="HS256",
    )


async def current_user_id(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> str:
    """The signed-in user's ID. Routes take it from here, never from the request."""
    expired = HTTPException(401, "Please sign in again.", headers={"WWW-Authenticate": "Bearer"})
    if creds is None:
        raise expired
    try:
        claims = jwt.decode(creds.credentials, jwt_secret(), algorithms=["HS256"],
                            options={"require": ["sub", "exp"]})
    except jwt.InvalidTokenError:
        raise expired
    user_id = claims["sub"]
    if not ObjectId.is_valid(user_id) or not await db.users.find_one({"_id": ObjectId(user_id)}, {"_id": 1}):
        raise expired
    return user_id


# --- RATE LIMITS ---

class RateLimiter:
    """Sliding window held in memory: counts reset on restart and are per process."""

    MAX_KEYS = 10_000

    def __init__(self, limit: int, window_s: int):
        self.limit, self.window_s = limit, window_s
        self._hits: dict[str, deque] = defaultdict(deque)

    def _recent(self, key: str) -> deque:
        hits = self._hits[key]
        cutoff = time.monotonic() - self.window_s
        while hits and hits[0] <= cutoff:
            hits.popleft()
        return hits

    def check(self, key: str) -> None:
        hits = self._recent(key)
        if len(hits) >= self.limit:
            wait = int(hits[0] + self.window_s - time.monotonic()) + 1
            raise HTTPException(429, "Too many attempts. Please wait a little and try again.",
                                headers={"Retry-After": str(wait)})
        if not hits:
            del self._hits[key]

    def record(self, key: str) -> None:
        if len(self._hits) >= self.MAX_KEYS:
            for old in list(self._hits):
                if not self._recent(old):
                    del self._hits[old]
        self._recent(key).append(time.monotonic())

    def hit(self, key: str) -> None:
        self.check(key)
        self.record(key)

    def clear(self, key: str) -> None:
        self._hits.pop(key, None)


def client_ip(request: Request) -> str:
    # Render sits behind Cloudflare, which sets this header itself. The first
    # X-Forwarded-For entry can be chosen by the caller, so it is not used.
    return request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "unknown")


auth_ip_limit = RateLimiter(limit=30, window_s=15 * 60)
failed_login_limit = RateLimiter(limit=10, window_s=15 * 60)
chat_minute_limit = RateLimiter(limit=15, window_s=60)
chat_day_limit = RateLimiter(limit=300, window_s=24 * 60 * 60)
greeting_limit = RateLimiter(limit=20, window_s=60)


def limit_auth_by_ip(request: Request) -> None:
    auth_ip_limit.hit(client_ip(request))
