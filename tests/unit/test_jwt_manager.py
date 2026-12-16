"""Unit tests for services.jwt_manager."""

from __future__ import annotations

import time

import pytest

from config.settings import Settings
from services.jwt_manager import JWTManager


@pytest.fixture
def jwt_manager():
    return JWTManager(Settings(jwt_secret="test-secret-123"))


def test_encode_decode_roundtrip(jwt_manager):
    token = jwt_manager.encode({"role": "desktop_client", "sub": "user-1"})
    payload = jwt_manager.decode(token)
    assert payload["role"] == "desktop_client"
    assert payload["sub"] == "user-1"
    assert payload["iss"] == "cafenet-desktop"
    assert payload["aud"] == "cafenet-api"


def test_expired_token(jwt_manager):
    token = jwt_manager.encode({"role": "desktop_client"}, ttl_seconds=0)
    time.sleep(0.01)
    assert jwt_manager.is_expired(token) is True


def test_valid_token_not_expired(jwt_manager):
    token = jwt_manager.encode({"role": "desktop_client"}, ttl_seconds=86400)
    assert jwt_manager.is_expired(token) is False


def test_bad_secret_rejected():
    good = JWTManager(Settings(jwt_secret="secret-a"))
    token = good.encode({"role": "desktop_client"})
    bad = JWTManager(Settings(jwt_secret="secret-b"))
    with pytest.raises(Exception):
        bad.decode(token)
