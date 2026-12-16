"""Unit tests for database.repositories using a temp SQLite DB."""

from __future__ import annotations

from uuid import uuid4

from database.models import Customer, DownloadLog, Order, OrderFile


def test_order_crud(repos):
    orders = repos["orders"]
    customers = repos["customers"]
    cid = uuid4()
    customers.upsert(Customer(id=cid, full_name="John", phone="+1"))
    order = Order(id=uuid4(), customer_id=cid, status="pending", total_files=2)
    orders.upsert(order)
    fetched = orders.get(order.id)
    assert fetched is not None
    assert fetched.status == "pending"
    assert fetched.total_files == 2

    orders.update_status(order.id, "completed")
    fetched = orders.get(order.id)
    assert fetched.status == "completed"

    remaining = orders.list_not_completed()
    assert all(o.id != order.id for o in remaining)


def test_order_list_not_completed(repos):
    orders = repos["orders"]
    orders.upsert(Order(id=uuid4(), status="pending"))
    orders.upsert(Order(id=uuid4(), status="completed"))
    pending = orders.list_not_completed()
    assert len(pending) == 1
    assert pending[0].status == "pending"


def test_file_crud(repos):
    files = repos["files"]
    orders = repos["orders"]
    oid = uuid4()
    orders.upsert(Order(id=oid, customer_id=None, status="pending"))
    file = OrderFile(
        id=uuid4(), order_id=oid, storage_path="c/o/f.pdf",
        original_name="f.pdf", mime_type="application/pdf", size_bytes=10,
        download_status="pending",
    )
    files.upsert(file)
    fetched = files.get(file.id)
    assert fetched is not None
    assert fetched.download_status == "pending"

    files.update_status(file.id, "verified", local_path="/tmp/f.pdf", checksum="abc")
    fetched = files.get(file.id)
    assert fetched.download_status == "verified"
    assert fetched.local_path == "/tmp/f.pdf"
    assert fetched.checksum_sha256 == "abc"


def test_file_list_by_order(repos):
    files = repos["files"]
    orders = repos["orders"]
    oid = uuid4()
    other_id = uuid4()
    orders.upsert(Order(id=oid, customer_id=None, status="pending"))
    orders.upsert(Order(id=other_id, customer_id=None, status="pending"))
    files.upsert(OrderFile(id=uuid4(), order_id=oid, storage_path="a", original_name="a.pdf",
                           mime_type="application/pdf", size_bytes=1, download_status="pending"))
    files.upsert(OrderFile(id=uuid4(), order_id=other_id, storage_path="b", original_name="b.pdf",
                           mime_type="application/pdf", size_bytes=1, download_status="pending"))
    assert len(files.list_by_order(oid)) == 1


def test_file_list_pending(repos):
    files = repos["files"]
    orders = repos["orders"]
    oid = uuid4()
    orders.upsert(Order(id=oid, customer_id=None, status="pending"))
    files.upsert(OrderFile(id=uuid4(), order_id=oid, storage_path="a", original_name="a.pdf",
                           mime_type="application/pdf", size_bytes=1, download_status="pending"))
    files.upsert(OrderFile(id=uuid4(), order_id=oid, storage_path="b", original_name="b.pdf",
                           mime_type="application/pdf", size_bytes=1, download_status="completed"))
    pending = files.list_pending()
    assert len(pending) == 1
    assert pending[0].download_status == "pending"


def test_customer_upsert_and_phone(repos):
    customers = repos["customers"]
    cid = uuid4()
    customers.upsert(Customer(id=cid, full_name="John Doe", phone="+1234"))
    fetched = customers.get_by_phone("+1234")
    assert fetched is not None
    assert fetched.full_name == "John Doe"


def test_download_log_crud(repos):
    logs = repos["logs"]
    orders = repos["orders"]
    files = repos["files"]
    oid = uuid4()
    fid = uuid4()
    orders.upsert(Order(id=oid, customer_id=None, status="pending"))
    files.upsert(OrderFile(id=fid, order_id=oid, storage_path="a", original_name="a.pdf",
                           mime_type="application/pdf", size_bytes=1, download_status="pending"))
    logs.insert(DownloadLog(order_id=oid, file_id=fid, event_type="started", message="hi"))
    entries = logs.list_by_order(oid)
    assert len(entries) == 1
    assert entries[0].event_type == "started"
    assert entries[0].message == "hi"
