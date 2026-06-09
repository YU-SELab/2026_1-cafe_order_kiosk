from __future__ import annotations

from cafe_order_kiosk.models import Order, OrderStatus
from cafe_order_kiosk.utils import format_money


def format_receipt(order: Order) -> str:
    if order.status is not OrderStatus.PAID or order.payment is None:
        raise ValueError("Receipt is available only for paid orders")

    lines = [
        "=" * 36,
        "Cafe Order Kiosk Receipt",
        f"Order: #{order.id}",
        f"Paid at: {order.payment.paid_at.isoformat(timespec='seconds')}",
        f"Payment: {order.payment.method}",
        "-" * 36,
    ]

    for index, item in enumerate(order.items, start=1):
        options = f" [{', '.join(item.options)}]" if item.options else ""
        lines.append(f"{index}. {item.name}{options} x{item.quantity}")
        lines.append(f"   {format_money(item.line_total)} won")

    if order.note:
        lines.extend(("-" * 36, f"Note: {order.note}"))

    lines.extend(
        (
            "-" * 36,
            f"Total: {format_money(order.total)} won",
            "=" * 36,
        )
    )
    return "\n".join(lines)
