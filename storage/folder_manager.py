"""Local folder structure management for downloaded files."""

from __future__ import annotations

from pathlib import Path

from utils.helpers import sanitize_customer_folder, sanitize_filename


class FolderManager:
    """Manages the local folder layout.

    Layout: {base}/{customer_id}/{order_id}/{sanitized_filename}
    (customer_id is unique, so no customer name is required in the path.)
    """

    def __init__(self, base_path: str) -> None:
        self.base_path = Path(base_path).expanduser().resolve()

    def order_folder(self, customer_id: str, order_id: str) -> Path:
        return self.base_path / str(customer_id) / str(order_id)

    def file_path(self, customer_id: str, order_id: str,
                  filename: str) -> Path:
        return self.order_folder(customer_id, order_id) / sanitize_filename(filename)

    def customer_folder(self, customer_name: str, customer_id: str) -> Path:
        """Named variant: {base}/{sanitized_name}_{customer_id}."""
        return self.base_path / sanitize_customer_folder(customer_name, customer_id)

    def ensure_order_folder(self, customer_id: str, order_id: str) -> Path:
        folder = self.order_folder(customer_id, order_id)
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def temp_path(self, final_path: Path) -> Path:
        """Return the `.part` temp path used during download."""
        return Path(str(final_path) + ".part")

    def cleanup_temp(self, final_path: Path) -> None:
        temp = self.temp_path(final_path)
        try:
            if temp.exists():
                temp.unlink()
        except OSError:
            pass

    def list_part_files(self, folder: Path) -> list[Path]:
        """List orphaned `.part` files in a folder (for sync cleanup/resume)."""
        if not folder.exists():
            return []
        return sorted(folder.glob("*.part"))

    def exists(self, path: Path) -> bool:
        return path.exists()
