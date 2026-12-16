"""Windows Credential Manager wrapper for secret storage."""

from __future__ import annotations

import keyring

from utils.constants import (
    CREDENTIAL_JWT_KEY,
    CREDENTIAL_JWT_SECRET_KEY,
    CREDENTIAL_MANAGER_SERVICE,
)


class Credentials:
    """Thin wrapper around `keyring` backed by Windows Credential Manager."""

    @staticmethod
    def set_jwt(token: str) -> None:
        keyring.set_password(CREDENTIAL_MANAGER_SERVICE, CREDENTIAL_JWT_KEY, token)

    @staticmethod
    def get_jwt() -> str | None:
        return keyring.get_password(CREDENTIAL_MANAGER_SERVICE, CREDENTIAL_JWT_KEY)

    @staticmethod
    def delete_jwt() -> None:
        try:
            keyring.delete_password(CREDENTIAL_MANAGER_SERVICE, CREDENTIAL_JWT_KEY)
        except keyring.errors.NoKeyringError:
            pass
        except Exception:  # pragma: no cover - best effort cleanup
            pass

    @staticmethod
    def set_jwt_secret(secret: str) -> None:
        keyring.set_password(
            CREDENTIAL_MANAGER_SERVICE, CREDENTIAL_JWT_SECRET_KEY, secret
        )

    @staticmethod
    def get_jwt_secret() -> str | None:
        return keyring.get_password(CREDENTIAL_MANAGER_SERVICE, CREDENTIAL_JWT_SECRET_KEY)

    @staticmethod
    def delete_jwt_secret() -> None:
        try:
            keyring.delete_password(
                CREDENTIAL_MANAGER_SERVICE, CREDENTIAL_JWT_SECRET_KEY
            )
        except keyring.errors.NoKeyringError:
            pass
        except Exception:  # pragma: no cover - best effort cleanup
            pass
