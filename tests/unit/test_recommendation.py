from cafe_order_kiosk.cli import get_barista_recommendation
from cafe_order_kiosk.kiosk_store import KioskStore


def test_recommend_tired_returns_available_menu() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["피곤함"])

    assert recommendation is not None
    assert recommendation.menu_item.name == "Cold Brew"


def test_recommend_low_caffeine_handles_spaced_keyword() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["카페인", "적은"])

    assert recommendation is not None
    assert recommendation.menu_item.name == "Chamomile Tea"


def test_recommend_unknown_keyword_returns_none() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["매운맛"])

    assert recommendation is None


def test_recommend_negated_keyword_returns_none() -> None:
    store = KioskStore.with_default_menu()

    recommendation = get_barista_recommendation(store, ["안달달한"])

    assert recommendation is None
