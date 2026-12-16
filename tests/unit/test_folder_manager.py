"""Unit tests for storage.folder_manager."""

from __future__ import annotations

import pytest

from storage.folder_manager import FolderManager


@pytest.fixture
def fm(tmp_path):
    return FolderManager(str(tmp_path / "base"))


def test_order_folder_and_file_path(fm):
    folder = fm.order_folder("cust-1", "ord-2")
    assert folder == fm.base_path / "cust-1" / "ord-2"
    fp = fm.file_path("cust-1", "ord-2", "my file.pdf")
    assert fp == fm.base_path / "cust-1" / "ord-2" / "my file.pdf"


def test_ensure_order_folder_creates_dir(fm, tmp_path):
    created = fm.ensure_order_folder("cust-1", "ord-2")
    assert created.exists()
    assert created.is_dir()


def test_temp_path_and_cleanup(fm):
    final = fm.file_path("c", "o", "a.txt")
    temp = fm.temp_path(final)
    assert str(temp).endswith("a.txt.part")


def test_customer_folder_named_variant(fm):
    folder = fm.customer_folder("John Doe", "c1")
    assert folder == fm.base_path / "John Doe_c1"


def test_list_part_files(fm, tmp_path):
    folder = fm.order_folder("c", "o")
    folder.mkdir(parents=True)
    (folder / "a.txt.part").write_text("x")
    (folder / "b.txt").write_text("y")
    parts = fm.list_part_files(folder)
    assert len(parts) == 1
    assert parts[0].name == "a.txt.part"
