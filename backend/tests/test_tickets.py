import json
from tools import tickets


def test_create_and_delete_ticket_avoids_id_collision(tmp_path, monkeypatch):
    db_file = tmp_path / "tickets.json"
    monkeypatch.setattr(tickets, "TICKETS_FILE", str(db_file))

    r1 = tickets.create_ticket.invoke({"customer_name": "Alice", "issue_description": "Damaged cable"})
    r2 = tickets.create_ticket.invoke({"customer_name": "Bob", "issue_description": "Wrong item"})
    r3 = tickets.create_ticket.invoke({"customer_name": "Carol", "issue_description": "Missing manual"})
    assert "TKT001" in r1
    assert "TKT002" in r2
    assert "TKT003" in r3

    # Delete middle ticket and ensure next ticket uses TKT004 instead of colliding with TKT003
    del_res = tickets.delete_ticket.invoke(" #tkt002 ")
    assert "TKT002" in del_res
    assert "successfully deleted/closed" in del_res

    r4 = tickets.create_ticket.invoke({"customer_name": "Dave", "issue_description": "Return request"})
    assert "TKT004" in r4

    saved = json.loads(db_file.read_text(encoding="utf-8"))
    ids = [t["ticket_id"] for t in saved]
    assert ids == ["TKT001", "TKT003", "TKT004"]


def test_create_ticket_rejects_blank_or_placeholder_inputs(tmp_path, monkeypatch):
    db_file = tmp_path / "tickets.json"
    monkeypatch.setattr(tickets, "TICKETS_FILE", str(db_file))

    for bad_name in ["", "   ", "Customer Name", "unknown", "N/A"]:
        res = tickets.create_ticket.invoke({"customer_name": bad_name, "issue_description": "Broken item"})
        assert "ask the customer for their name" in res.lower()

    res_issue = tickets.create_ticket.invoke({"customer_name": "Alice", "issue_description": "   "})
    assert "description" in res_issue.lower()
    assert not db_file.exists()


def test_delete_ticket_not_found_and_blank(tmp_path, monkeypatch):
    db_file = tmp_path / "tickets.json"
    db_file.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(tickets, "TICKETS_FILE", str(db_file))

    assert "not found" in tickets.delete_ticket.invoke("TKT999").lower()
    assert "valid ticket id" in tickets.delete_ticket.invoke("  ").lower()


def test_corrupted_tickets_file_is_not_overwritten(tmp_path, monkeypatch):
    db_file = tmp_path / "tickets.json"
    raw = "{corrupted json!"
    db_file.write_text(raw, encoding="utf-8")
    monkeypatch.setattr(tickets, "TICKETS_FILE", str(db_file))

    create_res = tickets.create_ticket.invoke({"customer_name": "Alice", "issue_description": "Broken item"})
    delete_res = tickets.delete_ticket.invoke("TKT001")

    assert "error accessing tickets database" in create_res.lower()
    assert "error accessing tickets database" in delete_res.lower()
    assert db_file.read_text(encoding="utf-8") == raw
