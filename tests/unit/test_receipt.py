from cafe_order_kiosk.cli import build_receipt_text
from cafe_order_kiosk.kiosk_store import KioskStore


def test_build_receipt_text_contains_order_items_and_total() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order(note="takeout")

    store.add_item(order.id, menu_item_id=1, quantity=2, options=["ice"])
    store.add_item(order.id, menu_item_id=8, quantity=1)

    receipt = build_receipt_text(order)

    assert "카페 주문 영수증" in receipt
    assert f"주문 #{order.id}" in receipt
    assert "Americano [ice] x2" in receipt
    assert "Butter Croissant x1" in receipt
    assert "합계: 10,500원" in receipt


def test_build_receipt_text_contains_payment_info_after_payment() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=2, quantity=1)
    store.pay_order(order.id, method="card", amount=4000)

    receipt = build_receipt_text(order)

    assert "결제수단: card" in receipt
    assert "결제금액: 4,000원" in receipt