"""
Tool implementations for the support agent.
These simulate backend systems a real support agent would call.
"""
import json
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"

with open(DATA_DIR / "orders.json") as f:
    ORDERS = json.load(f)


def lookup_order(order_id: str) -> dict:
    """Look up an order by ID. Returns order details or an error."""
    order = ORDERS.get(order_id.upper().strip())
    if order is None:
        return {"error": f"No order found with ID '{order_id}'. Please double check the order ID."}
    return {"order_id": order_id.upper().strip(), **order}


def calculate_refund_eligibility(order_id: str) -> dict:
    """
    Calculate refund eligibility window for an order based on delivery date.
    Does NOT make the refund decision — just returns the facts needed to apply policy.
    """
    order = ORDERS.get(order_id.upper().strip())
    if order is None:
        return {"error": f"No order found with ID '{order_id}'."}

    if order["status"] != "delivered" or order["delivery_date"] is None:
        return {
            "order_id": order_id,
            "delivered": False,
            "status": order["status"],
            "note": "Order has not been delivered yet; standard refund rules do not apply.",
        }

    today = datetime(2026, 6, 23)
    delivered = datetime.strptime(order["delivery_date"], "%Y-%m-%d")
    days_since_delivery = (today - delivered).days

    return {
        "order_id": order_id,
        "delivered": True,
        "delivery_date": order["delivery_date"],
        "days_since_delivery": days_since_delivery,
        "refund_status": order.get("refund_status", "none"),
        "final_sale": order.get("note") == "item_marked_final_sale",
        "total": order["total"],
    }


def issue_refund(order_id: str, amount: float, reason: str) -> dict:
    """
    Issue a refund. In a real system this would call a payments API.
    Here we just simulate success and log it — this should only be CALLED
    by the agent after it has verified eligibility via policy reasoning.
    """
    order = ORDERS.get(order_id.upper().strip())
    if order is None:
        return {"error": f"Cannot issue refund: no order found with ID '{order_id}'."}

    # Simulate the refund being recorded
    order["refund_status"] = "refunded_this_session"
    return {
        "success": True,
        "order_id": order_id,
        "amount_refunded": amount,
        "reason": reason,
    }


def escalate_to_human(order_id: str, reason: str) -> dict:
    """Escalate the case to a human support agent."""
    return {
        "escalated": True,
        "order_id": order_id,
        "reason": reason,
        "message": "This case has been escalated to a human support agent who will follow up.",
    }


TOOL_IMPLEMENTATIONS = {
    "lookup_order": lookup_order,
    "calculate_refund_eligibility": calculate_refund_eligibility,
    "issue_refund": issue_refund,
    "escalate_to_human": escalate_to_human,
}
