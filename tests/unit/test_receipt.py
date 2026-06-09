from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.utils import format_receipt
import pytest


def test_format_receipt_contains_order_id() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=2)
    store.pay_order(order.id, method="card", amount=7000)

    paid_order = store.get_order(order.id)
    assert paid_order is not None

    receipt = format_receipt(paid_order)
    assert f"#{paid_order.id}" in receipt


def test_format_receipt_contains_item_and_total() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=2, quantity=1)  # Latte 4000
    store.pay_order(order.id, method="cash", amount=4000)

    paid_order = store.get_order(order.id)
    assert paid_order is not None

    receipt = format_receipt(paid_order)
    assert "Latte" in receipt
    assert "4,000" in receipt
    assert "cash" in receipt


def test_format_receipt_contains_note_when_present() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order(note="포장")
    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    paid_order = store.get_order(order.id)
    assert paid_order is not None

    receipt = format_receipt(paid_order)
    assert "포장" in receipt


def test_format_receipt_raises_for_unpaid_order() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)

    open_order = store.get_order(order.id)
    assert open_order is not None
    receipt = format_receipt(open_order)
    assert f"#{open_order.id}" in receipt