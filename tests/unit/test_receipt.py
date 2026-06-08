from datetime import datetime, timezone

from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.models import Order, OrderItem, OrderStatus, Payment
from cafe_order_kiosk.receipt import display_width, render_receipt


def test_display_width_counts_korean_as_two() -> None:
    assert display_width("abc") == 3
    assert display_width("커피") == 4
    assert display_width("a커") == 3


def test_render_receipt_contains_items_and_total() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order(note="for here")
    store.add_item(order.id, menu_item_id=1, quantity=2, options=["ice"])
    store.add_item(order.id, menu_item_id=2, quantity=1)

    order = store.get_order(order.id)
    assert order is not None

    receipt = render_receipt(order)

    assert "영수증" in receipt
    assert "Americano [ice]" in receipt
    assert "Latte" in receipt
    # 합계 = 3500*2 + 4000 = 11,000
    assert "11,000원" in receipt
    # 항목 수 = 3
    assert "항목 수" in receipt
    assert "for here" in receipt


def test_render_receipt_unpaid_has_no_payment_block() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)

    order = store.get_order(order.id)
    assert order is not None

    receipt = render_receipt(order)

    assert "진행중" in receipt
    assert "결제수단" not in receipt


def test_render_receipt_paid_shows_payment_details() -> None:
    paid_at = datetime(2026, 6, 7, 12, 0, 0, tzinfo=timezone.utc)
    order = Order(
        id=7,
        items=[OrderItem(menu_item_id=1, name="Americano", unit_price=3500, quantity=1)],
        status=OrderStatus.PAID,
        paid_at=paid_at,
        payment=Payment(method="card", amount=3500, paid_at=paid_at),
    )

    receipt = render_receipt(order)

    assert "결제완료" in receipt
    assert "결제수단" in receipt
    assert "card" in receipt
    assert "2026-06-07 12:00:00" in receipt


def test_render_receipt_empty_order_is_safe() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    order = store.get_order(order.id)
    assert order is not None

    receipt = render_receipt(order)

    assert "주문 항목 없음" in receipt
    assert "0원" in receipt


def test_render_receipt_lines_fit_width() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)

    order = store.get_order(order.id)
    assert order is not None

    receipt = render_receipt(order, width=40)
    # The framing lines define the receipt width; none should overflow it.
    for line in receipt.splitlines():
        assert display_width(line) <= 40
