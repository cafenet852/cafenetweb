"""Authenticated Supabase client wrapper using a custom desktop JWT."""

from __future__ import annotations

from typing import Any

from supabase import Client, create_client

from config.settings import Settings
from core.exceptions import AuthenticationError, SupabaseError
from services.jwt_manager import JWTManager
from utils.constants import SIGNED_URL_EXPIRY_SECONDS, SUPABASE_BUCKET
from utils.logging_config import log_event, logger


class SupabaseClient:
    """Thin wrapper around the Supabase client authenticated with a desktop JWT.

    The JWT (custom claims, HS256) is sent as a Bearer token on every request so
    RLS policies can authorize the `desktop_client` role.
    """

    def __init__(self, settings: Settings, jwt_manager: JWTManager) -> None:
        self.settings = settings
        self.jwt = jwt_manager
        self._client: Client | None = None
        self._token: str | None = None

    @property
    def client(self) -> Client:
        if self._client is None:
            if not self.settings.supabase_url or not self.settings.supabase_anon_key:
                raise AuthenticationError("Supabase URL and anon key are required")
            self._client = create_client(
                self.settings.supabase_url,
                self.settings.supabase_anon_key,
            )
        return self._client

    def _ensure_auth(self) -> str:
        token = self.jwt.get_token()
        if not token or self.jwt.needs_refresh(token):
            raise AuthenticationError("No valid JWT available; please authenticate")
        self._token = token
        self.client.postgrest.headers.update({"Authorization": f"Bearer {token}"})
        self.client.storage.headers.update({"Authorization": f"Bearer {token}"})
        return token

    # ------------------------------------------------------------------ Orders

    def get_pending_orders(self) -> list[dict]:
        self._ensure_auth()
        try:
            resp = (
                self.client.table("orders")
                .select("*, order_files(*)")
                .neq("status", "completed")
                .order("created_at", desc=True)
                .execute()
            )
            return resp.data or []
        except Exception as exc:  # pragma: no cover - network dependent
            raise SupabaseError(f"Failed to fetch pending orders: {exc}") from exc

    def get_order(self, order_id: str) -> dict | None:
        self._ensure_auth()
        try:
            resp = (
                self.client.table("orders")
                .select("*, order_files(*)")
                .eq("id", order_id)
                .single()
                .execute()
            )
            return resp.data
        except Exception as exc:  # pragma: no cover - network dependent
            raise SupabaseError(f"Failed to fetch order {order_id}: {exc}") from exc

    def update_order_status(self, order_id: str, status: str) -> None:
        self._ensure_auth()
        try:
            self.client.table("orders").update(
                {"status": status}
            ).eq("id", order_id).execute()
            log_event(logger, 20, "Order status updated", event_type="order_status_updated",
                      order_id=order_id)
        except Exception as exc:  # pragma: no cover - network dependent
            raise SupabaseError(f"Failed to update order status: {exc}") from exc

    # ------------------------------------------------------------------ Files

    def update_file_status(self, file_id: str, status: str,
                           local_path: str | None = None,
                           checksum: str | None = None) -> None:
        self._ensure_auth()
        payload: dict[str, Any] = {"download_status": status}
        if local_path is not None:
            payload["local_path"] = local_path
        if checksum is not None:
            payload["checksum_sha256"] = checksum
        try:
            self.client.table("order_files").update(payload).eq("id", file_id).execute()
            log_event(logger, 20, "File status updated", event_type="file_status_updated",
                      file_id=file_id)
        except Exception as exc:  # pragma: no cover - network dependent
            raise SupabaseError(f"Failed to update file status: {exc}") from exc

    def get_signed_download_url(self, storage_path: str) -> str:
        self._ensure_auth()
        try:
            resp = self.client.storage.from_(SUPABASE_BUCKET).create_signed_url(
                storage_path, SIGNED_URL_EXPIRY_SECONDS
            )
            signed_url = resp.get("signedURL") if isinstance(resp, dict) else None
            if not signed_url:
                raise SupabaseError("No signed URL returned")
            return signed_url
        except Exception as exc:  # pragma: no cover - network dependent
            raise SupabaseError(f"Failed to get signed download URL: {exc}") from exc

    # ------------------------------------------------------------------ Logs

    def insert_log(self, order_id: str | None, file_id: str | None,
                   event_type: str, message: str = "",
                   metadata: dict | None = None) -> None:
        self._ensure_auth()
        try:
            self.client.table("download_logs").insert({
                "order_id": order_id,
                "file_id": file_id,
                "event_type": event_type,
                "message": message,
                "metadata": metadata or {},
            }).execute()
        except Exception as exc:  # pragma: no cover - network dependent
            # Logging failure must not break the download flow.
            log_event(logger, 30, f"Failed to insert download log: {exc}",
                      event_type="log_insert_failed")
