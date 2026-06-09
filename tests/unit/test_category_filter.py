from __future__ import annotations

from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.models import MenuItem


def _store_with_mixed_menu() -> KioskStore:
    return KioskStore(
        menu_items=[
            MenuItem(id=1, name="Americano", price=3500, category="coffee"),
            MenuItem(id=2, name="Latte", price=4000, category="coffee"),
            MenuItem(id=3, name="Chamomile Tea", price=3800, category="tea"),
            MenuItem(id=4, name="Cheesecake", price=5200, category="dessert"),
        ]
    )


def test_list_menu_no_filter_returns_all() -> None:
    store = _store_with_mixed_menu()
    assert len(store.list_menu()) == 4


def test_list_menu_category_coffee() -> None:
    store = _store_with_mixed_menu()
    items = store.list_menu(category="coffee")
    assert all(item.category == "coffee" for item in items)
    assert len(items) == 2


def test_list_menu_category_nonexistent_returns_empty() -> None:
    store = _store_with_mixed_menu()
    assert store.list_menu(category="pizza") == []


def test_list_categories_sorted() -> None:
    store = _store_with_mixed_menu()
    assert store.list_categories() == ["coffee", "dessert", "tea"]


def test_list_categories_excludes_none() -> None:
    store = KioskStore(
        menu_items=[
            MenuItem(id=1, name="Mystery", price=1000, category=None),
            MenuItem(id=2, name="Americano", price=3500, category="coffee"),
        ]
    )
    assert store.list_categories() == ["coffee"]
