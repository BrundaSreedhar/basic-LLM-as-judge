"""Tool schemas exposed to Claude via the Messages API."""

TOOL_SCHEMAS = [
    {
        "name": "lookup_order",
        "description": "Look up an order's full details by order ID, including customer email, items, status, and dates.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "The order ID, e.g. 'ORD-1001'."}
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "calculate_refund_eligibility",
        "description": (
            "Get the facts needed to determine refund eligibility for an order: delivery status, "
            "days since delivery, current refund status, and whether the item is final-sale. "
            "Does NOT decide eligibility — you must apply the refund policy yourself using these facts."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "The order ID, e.g. 'ORD-1001'."}
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "issue_refund",
        "description": (
            "Issue a refund for an order. Only call this after verifying via policy that the refund "
            "is clearly eligible. Never call this for final-sale items, undelivered orders, or "
            "already-refunded orders, or for defect claims (those must be escalated instead)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "amount": {"type": "number", "description": "The refund amount in USD."},
                "reason": {"type": "string", "description": "Brief reason for the refund."},
            },
            "required": ["order_id", "amount", "reason"],
        },
    },
    {
        "name": "escalate_to_human",
        "description": (
            "Escalate the case to a human support agent. Use for defect claims, cancellation "
            "requests, abusive customers, or any case not clearly covered by policy."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "Relevant order ID, or 'N/A' if none."},
                "reason": {"type": "string", "description": "Why this is being escalated."},
            },
            "required": ["order_id", "reason"],
        },
    },
]
