import json
from pathlib import Path

import pytest

from cafe_order_kiosk.json_store import JsonKioskStore
from cafe_order_kiosk.models import OrderStatus


@pytest.fixture
def store_path(tmp_path: Path) -> Path:
    return tmp_path / "orders.json"


def test_file_created_after_first_mutation(store_path: Path) -> None:
    store = JsonKioskStore.with_default_menu(path=store_path)
    assert not store_path.exists()

    store.create_order()

    assert store_path.exists()


def test_orders_persist_across_instances(store_path: Path) -> None:
    store = JsonKioskStore.with_default_menu(path=store_path)
    order = store.create_order(note="take-out")
    store.add_item(order.id, menu_item_id=1, quantity=2)

    reloaded = JsonKioskStore.with_default_menu(path=store_path)
    restored = reloaded.get_order(order.id)

    assert restored is not None
    assert restored.note == "take-out"
    assert len(restored.items) == 1
    assert restored.items[0].quantity == 2
    assert restored.total == 3500 * 2


def test_next_order_id_persists(store_path: Path) -> None:
    store = JsonKioskStore.with_default_menu(path=store_path)
    store.create_order()
    store.create_order()

    reloaded = JsonKioskStore.with_default_menu(path=store_path)
    new_order = reloaded.create_order()

    assert new_order.id == 3


def test_paid_order_persists(store_path: Path) -> None:
    store = JsonKioskStore.with_default_menu(path=store_path)
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    reloaded = JsonKioskStore.with_default_menu(path=store_path)
    restored = reloaded.get_order(order.id)

    assert restored is not None
    assert restored.status is OrderStatus.PAID
    assert restored.payment is not None
    assert restored.payment.method == "card"
    assert restored.payment.amount == 3500
    assert restored.paid_at is not None


def test_canceled_order_persists(store_path: Path) -> None:
    store = JsonKioskStore.with_default_menu(path=store_path)
    order = store.create_order()
    store.cancel_order(order.id)

    reloaded = JsonKioskStore.with_default_menu(path=store_path)
    restored = reloaded.get_order(order.id)

    assert restored is not None
    assert restored.status is OrderStatus.CANCELED
    assert restored.canceled_at is not None


def test_remove_item_persists(store_path: Path) -> None:
    store = JsonKioskStore.with_default_menu(path=store_path)
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.add_item(order.id, menu_item_id=2, quantity=1)
    store.remove_item(order.id, line_index=1)

    reloaded = JsonKioskStore.with_default_menu(path=store_path)
    restored = reloaded.get_order(order.id)

    assert restored is not None
    assert len(restored.items) == 1
    assert restored.items[0].menu_item_id == 2


def test_order_options_persist(store_path: Path) -> None:
    store = JsonKioskStore.with_default_menu(path=store_path)
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1, options=["ice", "extra shot"])

    reloaded = JsonKioskStore.with_default_menu(path=store_path)
    restored = reloaded.get_order(order.id)

    assert restored is not None
    assert restored.items[0].options == ["ice", "extra shot"]


def test_json_file_is_valid_json(store_path: Path) -> None:
    store = JsonKioskStore.with_default_menu(path=store_path)
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)

    data = json.loads(store_path.read_text(encoding="utf-8"))
    assert "next_order_id" in data
    assert "orders" in data
    assert len(data["orders"]) == 1
