import pytest

from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.validation import (
    MAX_ITEMS_PER_ORDER,
    MAX_NOTE_LENGTH,
    MAX_OPTION_LENGTH,
    MAX_OPTIONS_PER_ITEM,
    MAX_QUANTITY,
    ValidationError,
    clean_note,
    clean_options,
    validate_quantity,
)


def test_validate_quantity_accepts_in_range() -> None:
    assert validate_quantity(1) == 1
    assert validate_quantity(MAX_QUANTITY) == MAX_QUANTITY


def test_validate_quantity_rejects_zero_and_negative() -> None:
    with pytest.raises(ValidationError):
        validate_quantity(0)
    with pytest.raises(ValidationError):
        validate_quantity(-5)


def test_validate_quantity_rejects_over_max() -> None:
    with pytest.raises(ValidationError):
        validate_quantity(MAX_QUANTITY + 1)


def test_validate_quantity_rejects_bool() -> None:
    with pytest.raises(ValidationError):
        validate_quantity(True)


def test_clean_options_strips_and_dedupes() -> None:
    assert clean_options(["  ice ", "ICE", "hot"]) == ["ice", "hot"]


def test_clean_options_drops_empty() -> None:
    assert clean_options(["", "  ", "ice"]) == ["ice"]


def test_clean_options_none_returns_empty() -> None:
    assert clean_options(None) == []


def test_clean_options_rejects_control_char() -> None:
    with pytest.raises(ValidationError):
        clean_options(["ic\x00e"])


def test_clean_options_rejects_too_long() -> None:
    with pytest.raises(ValidationError):
        clean_options(["x" * (MAX_OPTION_LENGTH + 1)])


def test_clean_options_rejects_too_many() -> None:
    with pytest.raises(ValidationError):
        clean_options([f"opt{index}" for index in range(MAX_OPTIONS_PER_ITEM + 1)])


def test_clean_note_normalizes_whitespace() -> None:
    assert clean_note("  hello   world ") == "hello world"


def test_clean_note_empty_becomes_none() -> None:
    assert clean_note("   ") is None
    assert clean_note(None) is None


def test_clean_note_rejects_too_long() -> None:
    with pytest.raises(ValidationError):
        clean_note("x" * (MAX_NOTE_LENGTH + 1))


def test_clean_note_rejects_control_char() -> None:
    with pytest.raises(ValidationError):
        clean_note("bad\x07note")


def test_add_item_rejects_excessive_quantity() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    with pytest.raises(ValidationError):
        store.add_item(order.id, menu_item_id=1, quantity=MAX_QUANTITY + 1)
    refreshed = store.get_order(order.id)
    assert refreshed is not None
    assert refreshed.items == []  # 거부됐으면 항목이 들어가면 안 됨


def test_add_item_dedupes_and_cleans_options() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1, options=["ice", "ICE", " ice "])
    refreshed = store.get_order(order.id)
    assert refreshed is not None
    assert refreshed.items[0].options == ["ice"]


def test_add_item_caps_items_per_order() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    for _ in range(MAX_ITEMS_PER_ORDER):
        store.add_item(order.id, menu_item_id=1, quantity=1)
    with pytest.raises(ValueError):
        store.add_item(order.id, menu_item_id=1, quantity=1)


def test_create_order_sanitizes_note() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order(note="  급해요   빨리 ")
    assert order.note == "급해요 빨리"
