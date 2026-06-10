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


def test_pay_order_success() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    order = store.get_order(order.id)
    assert order is not None
    assert order.status is OrderStatus.PAID
    assert order.payment is not None
    assert order.payment.method == "card"


def test_pay_order_amount_mismatch() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)

    with pytest.raises(ValueError, match="Payment amount does not match total"):
        store.pay_order(order.id, method="card", amount=1000)


def test_cancel_paid_order_is_error() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    with pytest.raises(ValueError, match="Paid order cannot be canceled"):
        store.cancel_order(order.id)


def test_sales_report_counts_only_paid_orders() -> None:
    store = KioskStore.with_default_menu()

    paid_order = store.create_order()
    store.add_item(paid_order.id, menu_item_id=1, quantity=2)
    store.add_item(paid_order.id, menu_item_id=2, quantity=1)
    store.pay_order(paid_order.id, method="card", amount=11000)

    open_order = store.create_order()
    store.add_item(open_order.id, menu_item_id=10, quantity=1)

    canceled_order = store.create_order()
    store.cancel_order(canceled_order.id)

    report = store.get_sales_report()

    assert report.paid_order_count == 1
    assert report.open_order_count == 1
    assert report.canceled_order_count == 1
    assert report.total_sales == 11000
    assert report.total_items_sold == 3
    assert report.average_order_amount == 11000
    assert report.best_seller is not None
    assert report.best_seller.name == "Americano"


def test_sales_report_menu_and_payment_sorting() -> None:
    store = KioskStore.with_default_menu()

    first_order = store.create_order()
    store.add_item(first_order.id, menu_item_id=1, quantity=1)
    store.add_item(first_order.id, menu_item_id=10, quantity=1)
    store.pay_order(first_order.id, method="card", amount=8700)

    second_order = store.create_order()
    store.add_item(second_order.id, menu_item_id=10, quantity=1)
    store.pay_order(second_order.id, method="cash", amount=5200)

    report = store.get_sales_report()

    assert [item.name for item in report.menu_sales[:2]] == ["Cheesecake", "Americano"]
    assert report.menu_sales[0].quantity == 2
    assert report.menu_sales[0].sales_amount == 10400
    assert [payment.method for payment in report.payment_sales] == ["card", "cash"]
