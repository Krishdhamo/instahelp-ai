import json
from tools import orders


def test_check_order_status_shipped_includes_items():
    result = orders.check_order_status.invoke("ORD123")
    assert "Order ORD123 is 'shipped'" in result
    assert "2026-04-20" in result
    assert "2026-04-26" in result
    assert "Wireless Headphones" in result
    assert "USB-C Cable" in result


def test_check_order_status_normalizes_case_hash_and_whitespace():
    result = orders.check_order_status.invoke("  #ord123 ")
    assert "Order ORD123 is 'shipped'" in result


def test_check_order_status_null_shipping_date_handled_cleanly():
    result = orders.check_order_status.invoke("ORD456")
    assert "Order ORD456 is 'processing'" in result
    assert "Not yet shipped" in result
    assert "None" not in result
    assert "Mechanical Keyboard" in result


def test_check_order_status_missing_and_empty():
    assert "not found" in orders.check_order_status.invoke("ORD999").lower()
    assert "valid order id" in orders.check_order_status.invoke("   ").lower()


def test_check_order_status_handles_missing_and_corrupt_db(tmp_path, monkeypatch):
    missing = tmp_path / "missing.json"
    monkeypatch.setattr(orders, "ORDERS_FILE", str(missing))
    assert "not found" in orders.check_order_status.invoke("ORD123").lower()

    corrupt = tmp_path / "orders.json"
    corrupt.write_text("{bad json", encoding="utf-8")
    monkeypatch.setattr(orders, "ORDERS_FILE", str(corrupt))
    assert "error parsing orders database" in orders.check_order_status.invoke("ORD123").lower()

    valid = tmp_path / "valid.json"
    valid.write_text(json.dumps([{"order_id": "ORD001", "status": "delivered"}]), encoding="utf-8")
    monkeypatch.setattr(orders, "ORDERS_FILE", str(valid))
    res = orders.check_order_status.invoke("ord001")
    assert "Order ORD001 is 'delivered'" in res
