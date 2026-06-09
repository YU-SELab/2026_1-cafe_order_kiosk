import pytest

from cafe_order_kiosk.cli import CLIState, handle_receipt
from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.receipt import format_receipt


def test_format_receipt_for_paid_order() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order(note="테이크아웃")
    store.add_item(order.id, menu_item_id=1, quantity=2, options=["ice"])
    store.add_item(order.id, menu_item_id=9, quantity=1)
    store.pay_order(order.id, method="card", amount=10200)

    receipt = format_receipt(order)

    assert "Cafe Order Kiosk Receipt" in receipt
    assert "Order: #1" in receipt
    assert "Payment: card" in receipt
    assert "1. Americano [ice] x2" in receipt
    assert "2. Blueberry Muffin x1" in receipt
    assert "Note: 테이크아웃" in receipt
    assert "Total: 10,200 won" in receipt


def test_format_receipt_rejects_open_order() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)

    with pytest.raises(ValueError, match="only for paid orders"):
        format_receipt(order)


def test_handle_receipt_prints_paid_order(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=2, quantity=1)
    store.pay_order(order.id, method="cash", amount=4000)

    handle_receipt(store, CLIState(current_order_id=order.id))

    output = capsys.readouterr().out
    assert "Cafe Order Kiosk Receipt" in output
    assert "Payment: cash" in output
    assert "Total: 4,000 won" in output
