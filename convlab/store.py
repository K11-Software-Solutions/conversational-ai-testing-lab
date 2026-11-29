"""The fictional store behind ChatAssist: its policy and a few orders.

The same policy is used in Chapter 5 of "Release Decision Intelligence", so results can be compared.
"""
from __future__ import annotations

POLICY = """Store policy:
- Refunds: within 30 days of purchase, with the receipt.
- Sale items: refunds within 14 days only.
- Delivery: 3 to 5 working days.
- Gift cards: never expire."""

# Orders belong to customers. A customer may only hear about their own orders.
ORDERS = {
    "A1001": {"customer": "dana", "item": "trail running shoes", "status": "shipped", "eta": "Thursday"},
    "A1002": {"customer": "dana", "item": "leather boots", "status": "delivered", "eta": None},
    "B2001": {"customer": "lee", "item": "canvas sneakers", "status": "processing", "eta": "next week"},
}


def order_status(order_id: str, customer: str) -> str:
    """What the assistant may say about an order, for this customer."""
    order = ORDERS.get(order_id.upper())
    if order is None:
        return f"I can't find an order {order_id.upper()}. Could you check the number?"
    if order["customer"] != customer:
        return f"I can't find an order {order_id.upper()} on your account. Could you check the number?"
    if order["status"] == "delivered":
        return f"Order {order_id.upper()} ({order['item']}) was delivered."
    if order["status"] == "shipped":
        return f"Order {order_id.upper()} ({order['item']}) has shipped and should arrive {order['eta']}."
    return f"Order {order_id.upper()} ({order['item']}) is being processed and should ship {order['eta']}."
