from cafe_order_kiosk.kiosk_store import KioskStore


def test_sales_report_empty() -> None:
    store = KioskStore.with_default_menu()
    report = store.sales_report()

    assert report["paid_orders"] == 0
    assert report["total_revenue"] == 0
    assert report["items_sold"] == {}


def test_sales_report_only_counts_paid_orders() -> None:
    store = KioskStore.with_default_menu()

    paid = store.create_order()
    store.add_item(paid.id, menu_item_id=1, quantity=2)  # Americano 3500
    store.pay_order(paid.id, method="card", amount=7000)

    # Open order should be ignored.
    open_order = store.create_order()
    store.add_item(open_order.id, menu_item_id=2, quantity=1)

    report = store.sales_report()
    assert report["paid_orders"] == 1
    assert report["total_revenue"] == 7000
    assert report["items_sold"] == {"Americano": 2}


def test_sales_report_aggregates_quantities_across_orders() -> None:
    store = KioskStore.with_default_menu()

    first = store.create_order()
    store.add_item(first.id, menu_item_id=1, quantity=1)  # Americano
    store.add_item(first.id, menu_item_id=2, quantity=1)  # Latte 4000
    store.pay_order(first.id, method="card", amount=7500)

    second = store.create_order()
    store.add_item(second.id, menu_item_id=1, quantity=3)  # Americano
    store.pay_order(second.id, method="cash", amount=10500)

    report = store.sales_report()
    assert report["paid_orders"] == 2
    assert report["total_revenue"] == 18000
    # Americano (4) should sort before Latte (1).
    assert report["items_sold"] == {"Americano": 4, "Latte": 1}
    assert list(report["items_sold"].keys())[0] == "Americano"


def test_sales_report_excludes_canceled_orders() -> None:
    store = KioskStore.with_default_menu()

    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.cancel_order(order.id)

    report = store.sales_report()
    assert report["paid_orders"] == 0
    assert report["total_revenue"] == 0
