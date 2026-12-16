"""File integrity verification via SHA-256 checksums."""

from __future__ import annotations

from pathlib import Path

from utils.helpers import sha256_file


class FileVerifier:
    """Verifies downloaded file integrity against an expected SHA-256 checksum."""

    def verify(self, file_path: str | Path, expected_checksum: str | None) -> bool:
        """Return True if the file's SHA-256 matches the expected checksum.

        If no expected checksum is provided, verification is skipped (True).
        """
        if not expected_checksum:
            return True
        path = Path(file_path)
        if not path.exists():
            return False
        actual = sha256_file(path)
        return actual.lower() == expected_checksum.lower()

    def compute(self, file_path: str | Path) -> str:
        return sha256_file(file_path)
