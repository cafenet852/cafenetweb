"""JWT management: creation, storage (Credential Manager), refresh, expiry."""

from __future__ import annotations

import time
from typing import Any

import jwt

from config.credentials import Credentials
from config.settings import Settings
from core.exceptions import AuthenticationError


class JWTManager:
    """Encodes/decodes desktop JWTs and persists them in Windows Credential Manager.

    The JWT is issued by the backend/Edge Function; this manager holds the secret
    used to validate/refresh it and refreshes before expiry.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._secret = settings.jwt_secret or Credentials.get_jwt_secret()

    @property
    def secret(self) -> str:
        if not self._secret:
            # Fall back to env-provided secret; never log it.
            self._secret = self.settings.jwt_secret
        if not self._secret:
            raise AuthenticationError("JWT secret not configured")
        return self._secret

    def store_secret(self, secret: str) -> None:
        self._secret = secret
        Credentials.set_jwt_secret(secret)

    def encode(self, claims: dict[str, Any], ttl_seconds: int = 86400) -> str:
        now = int(time.time())
        payload = {
            "iat": now,
            "exp": now + ttl_seconds,
            "iss": self.settings.jwt_issuer,
            "aud": self.settings.jwt_audience,
            **claims,
        }
        return jwt.encode(payload, self.secret, algorithm="HS256")

    def decode(self, token: str) -> dict:
        try:
            return jwt.decode(
                token,
                self.secret,
                algorithms=["HS256"],
                issuer=self.settings.jwt_issuer,
                audience=self.settings.jwt_audience,
            )
        except jwt.ExpiredSignatureError as exc:
            raise AuthenticationError("JWT has expired") from exc
        except jwt.InvalidTokenError as exc:
            raise AuthenticationError("Invalid JWT") from exc

    def is_expired(self, token: str, leeway_seconds: int = 60) -> bool:
        """Return True if the token is expired or within the refresh window."""
        try:
            payload = jwt.decode(
                token,
                self.secret,
                algorithms=["HS256"],
                options={"verify_exp": False},
                issuer=self.settings.jwt_issuer,
                audience=self.settings.jwt_audience,
            )
        except Exception:
            return True
        exp = int(payload.get("exp", 0) or 0)
        return int(time.time()) + leeway_seconds >= exp

    def store_token(self, token: str) -> None:
        Credentials.set_jwt(token)

    def get_token(self) -> str | None:
        return Credentials.get_jwt()

    def delete_token(self) -> None:
        Credentials.delete_jwt()

    def needs_refresh(self, token: str | None) -> bool:
        if not token:
            return True
        return self.is_expired(token)
