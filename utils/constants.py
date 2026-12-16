"""Application constants for CafeNet File Receiver."""

from __future__ import annotations

APP_NAME = "CafeNet File Receiver"
APP_VERSION = "1.0.0"
ORG_NAME = "CafeNet"

# Default local storage base (overridable via settings / env)
DEFAULT_STORAGE_BASE = r"D:\CafeNet\Customers"

# Supported file types and limits
ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".doc", ".docx"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB
MAX_TOTAL_SIZE_BYTES = 200 * 1024 * 1024  # 200 MB per order

# Supabase
SUPABASE_BUCKET = "cafenet-documents"
SIGNED_URL_EXPIRY_SECONDS = 3600  # 1 hour

# Download / concurrency defaults
DEFAULT_MAX_CONCURRENT_DOWNLOADS = 3
DEFAULT_DOWNLOAD_RETRY_ATTEMPTS = 3
RECONNECT_BASE_DELAY = 1  # seconds
RECONNECT_MAX_DELAY = 60  # seconds
HEARTBEAT_INTERVAL_SECONDS = 30

# Logging
LOG_LEVEL_DEFAULT = "INFO"
LOG_RETENTION_DAYS_DEFAULT = 30
LOG_ROTATION = "1 day"

# UI
DEFAULT_THEME = "system"  # system | light | dark
PRIMARY_COLOR = "#2563EB"
SUCCESS_COLOR = "#16A34A"
WARNING_COLOR = "#D97706"
ERROR_COLOR = "#DC2626"

# Registry / auto-start
AUTO_START_REGISTRY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
AUTO_START_REGISTRY_VALUE = "CafeNetFileReceiver"

# Credential manager service name
CREDENTIAL_MANAGER_SERVICE = "CafeNetFileReceiver"
CREDENTIAL_JWT_KEY = "jwt_token"
CREDENTIAL_JWT_SECRET_KEY = "jwt_secret"
