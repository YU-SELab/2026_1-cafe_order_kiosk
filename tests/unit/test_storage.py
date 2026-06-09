import pytest

from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.models import OrderStatus


def test_create_order_and_add_items_total() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order(note="hot")

    store.add_item(order.id, menu_item_id=1, quantity=2, options=["ice"])
    store.add_item(order.id, menu_item_id=2, quantity=1)

    order = store.get_order(order.id)
    assert order is not None
    assert order.total == 3500 * 2 + 4000
    assert order.status is OrderStatus.OPEN


def test_remove_item_updates_total() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.add_item(order.id, menu_item_id=2, quantity=1)
    store.remove_item(order.id, line_index=1)

    order = store.get_order(order.id)
    assert order is not None
    assert order.total == 4000


def test_pay_order_success_with_card() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    paid_order, change = store.pay_order(order.id, method="card", amount=3500)

    assert paid_order.status is OrderStatus.PAID
    assert paid_order.payment is not None
    assert paid_order.payment.method == "card"
    assert change == 0


def test_pay_order_success_with_cash_and_change() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    paid_order, change = store.pay_order(order.id, method="cash", amount=5000)

    assert paid_order.status is OrderStatus.PAID
    assert paid_order.payment is not None
    assert paid_order.payment.method == "cash"
    assert change == 1500


def test_card_payment_amount_mismatch() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)

    with pytest.raises(
        ValueError,
        match="카드 결제 금액은 주문 합계와 정확히 일치해야 합니다.",
    ):
        store.pay_order(order.id, method="card", amount=1000)


def test_cash_payment_amount_less_than_total() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)

    with pytest.raises(
        ValueError,
        match="현금 결제 금액이 주문 합계보다 부족합니다.",
    ):
        store.pay_order(order.id, method="cash", amount=1000)


def test_unsupported_payment_method() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)

    with pytest.raises(ValueError, match="지원하지 않는 결제 수단입니다."):
        store.pay_order(order.id, method="coupon", amount=3500)


def test_cancel_paid_order_is_error() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    with pytest.raises(ValueError, match="Paid order cannot be canceled"):
        store.cancel_order(order.id)
