import json
import os
import re
import tempfile
import threading
from langchain_core.tools import tool

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
TICKETS_FILE = os.path.join(DATA_DIR, "tickets.json")

_TICKETS_LOCK = threading.Lock()
_TICKET_ID_RE = re.compile(r"^TKT(\d+)$", re.IGNORECASE)
_PLACEHOLDER_NAMES = {"", "customer", "customer name", "user", "unknown", "n/a", "none"}


def _load_tickets():
    if not os.path.exists(TICKETS_FILE):
        return []
    try:
        with open(TICKETS_FILE, "r", encoding="utf-8") as f:
            content = f.read()
            if not content.strip():
                return []
            data = json.loads(content)
            if not isinstance(data, list):
                raise ValueError("Tickets database must contain a JSON list.")
            return data
    except json.JSONDecodeError as e:
        raise ValueError(f"Corrupted tickets database: {e}") from e
    except OSError as e:
        raise ValueError(f"Unable to read tickets database: {e}") from e


def _save_tickets(tickets):
    directory = os.path.dirname(TICKETS_FILE)
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".tickets_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(tickets, f, indent=4)
            f.write("\n")
        os.replace(tmp_path, TICKETS_FILE)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def _next_ticket_id(tickets) -> str:
    max_num = 0
    for ticket in tickets:
        tid = str(ticket.get("ticket_id", "")).strip()
        match = _TICKET_ID_RE.match(tid)
        if match:
            max_num = max(max_num, int(match.group(1)))
    return f"TKT{(max_num + 1):03d}"


@tool
def create_ticket(customer_name: str, issue_description: str) -> str:
    """Useful for creating a new support ticket when the user wants to report an issue, return a product, or complain."""
    clean_name = (customer_name or "").strip()
    clean_issue = (issue_description or "").strip()

    if clean_name.lower() in _PLACEHOLDER_NAMES:
        return "Please ask the customer for their name before creating a support ticket."
    if not clean_issue:
        return "Please provide a description of the issue before creating a support ticket."

    with _TICKETS_LOCK:
        try:
            tickets = _load_tickets()
        except ValueError as e:
            return f"Error accessing tickets database: {str(e)}"

        new_id = _next_ticket_id(tickets)
        new_ticket = {
            "ticket_id": new_id,
            "customer_name": clean_name,
            "issue": clean_issue,
            "status": "open",
        }

        tickets.append(new_ticket)
        try:
            _save_tickets(tickets)
        except OSError as e:
            return f"Error saving ticket: {str(e)}"

    return f"Ticket successfully created! Your ticket ID is {new_id}."


@tool
def delete_ticket(ticket_id: str) -> str:
    """Useful for deleting or resolving a support ticket if the customer requests it to be closed."""
    normalized_id = (ticket_id or "").strip().lstrip("#").upper()
    if not normalized_id:
        return "Please provide a valid ticket ID to close or delete (for example, TKT001)."

    with _TICKETS_LOCK:
        try:
            tickets = _load_tickets()
        except ValueError as e:
            return f"Error accessing tickets database: {str(e)}"

        updated_tickets = [
            t for t in tickets if str(t.get("ticket_id", "")).strip().upper() != normalized_id
        ]

        if len(tickets) == len(updated_tickets):
            return f"Ticket {normalized_id} was not found."

        try:
            _save_tickets(updated_tickets)
        except OSError as e:
            return f"Error updating tickets database: {str(e)}"

    return f"Ticket {normalized_id} has been successfully deleted/closed."
