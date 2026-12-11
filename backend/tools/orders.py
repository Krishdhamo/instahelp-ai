import json
import os
from langchain_core.tools import tool

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
ORDERS_FILE = os.path.join(DATA_DIR, "orders.json")


@tool
def check_order_status(order_id: str) -> str:
    """Useful for checking the status of a specific order ID (e.g. ORD123)."""
    normalized_id = (order_id or "").strip().lstrip("#").upper()
    if not normalized_id:
        return "Please provide a valid order ID (for example, ORD123)."

    if not os.path.exists(ORDERS_FILE):
        return f"Error: Order database not found at {ORDERS_FILE}."

    try:
        with open(ORDERS_FILE, "r", encoding="utf-8") as f:
            content = f.read()
            orders = json.loads(content) if content.strip() else []
    except Exception as e:
        return f"Error parsing orders database: {str(e)}"

    for order in orders:
        if str(order.get("order_id", "")).strip().upper() == normalized_id:
            canonical_id = order.get("order_id", normalized_id)
            status = order.get("status") or "unknown"
            shipping = order.get("shipping_date") or "Not yet shipped"
            arrival = order.get("estimated_arrival") or "N/A"
            items = order.get("items") or []
            items_text = f" Items: {', '.join(str(item) for item in items)}." if items else ""
            return (
                f"Order {canonical_id} is '{status}'. "
                f"Shipped: {shipping}, Estimated arrival: {arrival}.{items_text}"
            )

    return f"Order {normalized_id} not found."
