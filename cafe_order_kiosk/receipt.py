from __future__ import annotations

from cafe_order_kiosk.models import Order, OrderStatus


def format_receipt(order: Order) -> str:
    """결제 완료된 주문의 영수증 문자열을 생성하여 반환한다."""
    if order.status is not OrderStatus.PAID:
        raise ValueError("결제 완료된 주문만 영수증을 출력할 수 있습니다.")

    lines: list[str] = []
    sep = "-" * 36

    lines.append("=" * 36)
    lines.append("         ☕ CAFE ORDER RECEIPT")
    lines.append("=" * 36)
    lines.append(f"주문 번호  : #{order.id}")

    paid_at = order.paid_at
    if paid_at is not None:
        lines.append(f"결제 일시  : {paid_at.strftime('%Y-%m-%d %H:%M:%S')}")

    if order.note:
        lines.append(f"메모       : {order.note}")

    lines.append(sep)
    lines.append(f"{'메뉴':<18} {'수량':>4} {'금액':>10}")
    lines.append(sep)

    for item in order.items:
        name_display = item.name if len(item.name) <= 16 else item.name[:15] + "…"
        lines.append(
            f"{name_display:<18} {item.quantity:>4} {item.line_total:>9,}원"
        )
        if item.options:
            lines.append(f"  옵션: {', '.join(item.options)}")

    lines.append(sep)
    lines.append(f"{'합계':<18} {'':>4} {order.total:>9,}원")

    if order.payment is not None:
        lines.append(f"결제 수단  : {order.payment.method}")
        lines.append(f"결제 금액  : {order.payment.amount:,}원")

    lines.append("=" * 36)
    lines.append("     감사합니다. 또 방문해주세요! 😊")
    lines.append("=" * 36)

    return "\n".join(lines)