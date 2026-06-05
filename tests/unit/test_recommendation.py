from cafe_order_kiosk.cli import (
    create_order_with_barista_recommendation,
    get_barista_recommendation,
)
from cafe_order_kiosk.kiosk_store import KioskStore


def test_recommend_tired_returns_available_menu() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["피곤함"])

    assert recommendation is not None
    assert recommendation.menu_item.name == "Cold Brew"


def test_recommend_sleepy_returns_tired_menu() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["잠와"])

    assert recommendation is not None
    assert recommendation.menu_item.name == "Cold Brew"


def test_recommend_all_nighter_returns_tired_menu() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["밤샘"])

    assert recommendation is not None
    assert recommendation.menu_item.name == "Cold Brew"


def test_recommend_low_caffeine_handles_spaced_keyword() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["카페인", "적은"])

    assert recommendation is not None
    assert recommendation.menu_item.name == "Chamomile Tea"


def test_recommend_night_returns_low_caffeine_menu() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["밤에"])

    assert recommendation is not None
    assert recommendation.menu_item.name == "Chamomile Tea"


def test_recommend_refreshing_menu() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["상큼한"])

    assert recommendation is not None
    assert recommendation.menu_item.name == "Lemonade"


def test_recommend_dessert_menu() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["디저트"])

    assert recommendation is not None
    assert recommendation.menu_item.name == "Cheesecake"


def test_recommend_soft_coffee_handles_spaced_keyword() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["부드러운", "커피"])

    assert recommendation is not None
    assert recommendation.menu_item.name == "Latte"


def test_recommend_unknown_keyword_returns_none() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["매운맛"])

    assert recommendation is None


def test_recommend_negated_keyword_returns_none() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["안달달한"])

    assert recommendation is None


def test_recommend_less_sweet_keyword_returns_none() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["덜달달한"])

    assert recommendation is None


def test_create_order_with_recommendation_adds_menu_item() -> None:
    store = KioskStore.with_default_menu()

    result = create_order_with_barista_recommendation(store, ["피곤함"])

    assert result is not None
    order_id, recommendation = result
    order = store.get_order(order_id)
    assert recommendation.menu_item.name == "Cold Brew"
    assert order is not None
    assert order.items[0].name == "Cold Brew"
    assert order.total == 4500


def test_create_order_with_unknown_recommendation_returns_none() -> None:
    store = KioskStore.with_default_menu()

    result = create_order_with_barista_recommendation(store, ["매운맛"])

    assert result is None
    assert store.list_orders() == []
