"""Async download orchestrator with concurrency, retry, verification."""

from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import aiofiles
import httpx

from database.models import DownloadLog, Order, OrderFile
from database.repositories import DownloadLogRepository, OrderFileRepository
from services.supabase_client import SupabaseClient
from storage.file_verifier import FileVerifier
from storage.folder_manager import FolderManager
from utils.constants import DEFAULT_DOWNLOAD_RETRY_ATTEMPTS
from utils.logging_config import log_event, logger


@dataclass
class DownloadResult:
    file_id: str
    success: bool
    local_path: str | None = None
    error: str | None = None


class DownloadManager:
    """Orchestrates concurrent, resumable, verified downloads from Supabase Storage."""

    def __init__(self, supabase: SupabaseClient, db_files: OrderFileRepository,
                 db_logs: DownloadLogRepository, folder: FolderManager,
                 verifier: FileVerifier,
                 max_concurrent: int = 3,
                 max_retries: int = DEFAULT_DOWNLOAD_RETRY_ATTEMPTS) -> None:
        self.supabase = supabase
        self.db_files = db_files
        self.db_logs = db_logs
        self.folder = folder
        self.verifier = verifier
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.max_retries = max_retries
        self._client: httpx.AsyncClient | None = None

    async def _http_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=httpx.Timeout(60.0))
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._aclose()

    async def _aclose(self) -> None:
        assert self._client is not None
        await self._client.aclose()
        self._client = None

    # ------------------------------------------------------------------ entry points

    async def download_order(self, order: Order, customer_id: str,
                             files: list[OrderFile]) -> list[DownloadResult]:
        results: list[DownloadResult] = []
        for file in files:
            results.append(await self.download_file(file, customer_id, str(order.id)))
        return results

    async def download_file(self, file: OrderFile, customer_id: str,
                            order_id: str) -> DownloadResult:
        async with self.semaphore:
            return await self._download_with_retry(file, customer_id, order_id)

    # ------------------------------------------------------------------ retry loop

    async def _download_with_retry(self, file: OrderFile, customer_id: str,
                                   order_id: str) -> DownloadResult:
        last_error: str | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                self.db_files.update_status(file.id, "downloading")
                result = await self._download_once(file, customer_id, order_id, attempt)
                if result.success:
                    return result
                last_error = result.error
            except Exception as exc:  # network / verification errors
                last_error = str(exc)
            self._log(order_id, str(file.id), "retry",
                      f"Attempt {attempt} failed: {last_error}",
                      {"attempt": attempt, "max_retries": self.max_retries})
            if attempt < self.max_retries:
                await asyncio.sleep(min(2 ** attempt, 30))
        self.db_files.update_status(file.id, "failed")
        self._log(order_id, str(file.id), "failed",
                  f"Download failed after {self.max_retries} attempts: {last_error}",
                  {"error": last_error})
        return DownloadResult(file_id=str(file.id), success=False, error=last_error)

    # ------------------------------------------------------------------ single attempt

    async def _download_once(self, file: OrderFile, customer_id: str,
                             order_id: str, attempt: int) -> DownloadResult:
        signed_url = self.supabase.get_signed_download_url(file.storage_path)
        client = await self._http_client()

        final_path = self.folder.file_path(customer_id, order_id, file.original_name)
        temp_path = self.folder.temp_path(final_path)
        self.folder.ensure_order_folder(customer_id, order_id)

        self._log(order_id, str(file.id), "started",
                  f"Downloading {file.original_name}",
                  {"size_bytes": file.size_bytes, "attempt": attempt})

        async with client.stream("GET", signed_url) as response:
            response.raise_for_status()
            async with aiofiles.open(temp_path, "wb") as fh:
                async for chunk in response.aiter_bytes(1024 * 1024):
                    if chunk:
                        await fh.write(chunk)

        if not self.verifier.verify(temp_path, file.checksum_sha256):
            raise VerificationError(f"Checksum mismatch for {file.original_name}")

        os.replace(temp_path, final_path)

        self.db_files.update_status(
            file.id, "completed", local_path=str(final_path),
            checksum=file.checksum_sha256,
        )
        self._log(order_id, str(file.id), "completed",
                  f"Downloaded and verified {file.original_name}",
                  {"local_path": str(final_path), "size_bytes": file.size_bytes})
        log_event(logger, 20, "File downloaded", event_type="file_downloaded",
                  file_id=str(file.id), order_id=order_id)
        return DownloadResult(file_id=str(file.id), success=True, local_path=str(final_path))

    # ------------------------------------------------------------------ logging helper

    def _log(self, order_id: str, file_id: str, event_type: str,
             message: str, metadata: dict[str, Any]) -> None:
        try:
            oid = UUID(order_id) if order_id else None
            fid = UUID(file_id) if file_id else None
        except ValueError:
            oid, fid = None, None
        self.db_logs.insert(DownloadLog(
            order_id=oid, file_id=fid, event_type=event_type,
            message=message, metadata=metadata,
        ))


class VerificationError(Exception):
    pass
