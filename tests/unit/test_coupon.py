import pytest

from cafe_order_kiosk.kiosk_store import KioskStore


def test_apply_coupon_reduces_order_total() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=2)
    store.apply_coupon(order.id, "WELCOME10")

    assert order.subtotal == 7000
    assert order.discount_amount == 700
    assert order.total == 6300
    assert order.coupon_code == "WELCOME10"
    assert order.discount_rate == 10


def test_apply_coupon_is_case_insensitive() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=2, quantity=1)
    store.apply_coupon(order.id, "coffee15")

    assert order.coupon_code == "COFFEE15"
    assert order.discount_rate == 15


def test_apply_invalid_coupon_raises_error() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    with pytest.raises(ValueError, match="Invalid coupon code"):
        store.apply_coupon(order.id, "NO_COUPON")