from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cafe_order_kiosk.models import Order


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def format_money(amount: int) -> str:
    return f"{amount:,}"


def format_receipt(order: Order) -> str:
    """결제 완료된 주문의 영수증 문자열을 반환합니다."""
    WIDTH = 32
    SEP = "-" * WIDTH

    lines: list[str] = []
    lines.append("=" * WIDTH)
    lines.append("CAFE ORDER KIOSK".center(WIDTH))
    lines.append("=" * WIDTH)

    lines.append(f"주문번호 : #{order.id}")

    if order.payment is not None:
        paid_at = order.payment.paid_at.astimezone()
        lines.append(f"결제일시 : {paid_at.strftime('%Y-%m-%d %H:%M:%S')}")
    if order.note:
        lines.append(f"메모 : {order.note}")

    lines.append(SEP)
    lines.append(f"{'품목':<16}{'수량':>4}{'금액':>12}")
    lines.append(SEP)

    for item in order.items:
        options = f" [{', '.join(item.options)}]" if item.options else ""
        name_str = item.name + options
        if len(name_str) > 16:
            name_str = name_str[:15] + "…"
        lines.append
        (f"{name_str:<16}{item.quantity:>4}{format_money(item.line_total):>12}")

    lines.append(SEP)
    lines.append(f"{'합계':<16}{format_money(order.total):>16}")

    if order.payment is not None:
        lines.append(f"{'결제수단':<16}{order.payment.method:>16}")

    lines.append("=" * WIDTH)
    lines.append("감사합니다! 또 방문해주세요.".center(WIDTH))
    lines.append("=" * WIDTH)

    return "\n".join(lines)