"""Custom exceptions for CafeNet File Receiver."""

from __future__ import annotations


class CafeNetError(Exception):
    """Base exception for all CafeNet errors."""


class ConfigurationError(CafeNetError):
    """Raised when configuration is missing or invalid."""


class AuthenticationError(CafeNetError):
    """Raised when authentication with Supabase fails."""


class SupabaseError(CafeNetError):
    """Raised when a Supabase API call fails."""


class RealtimeError(CafeNetError):
    """Raised when the Realtime subscription fails."""


class DownloadError(CafeNetError):
    """Raised when a file download fails."""


class VerificationError(CafeNetError):
    """Raised when file integrity verification fails."""


class StorageError(CafeNetError):
    """Raised when local storage operations fail."""


class DatabaseError(CafeNetError):
    """Raised when local SQLite operations fail."""

