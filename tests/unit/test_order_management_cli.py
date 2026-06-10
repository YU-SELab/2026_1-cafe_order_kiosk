from cafe_order_kiosk.cli import (
    CLIState,
    build_order_summary_line,
    handle_cancel_order,
    handle_select_order,
)
from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.models import OrderStatus


def test_build_order_summary_line_contains_status_item_count_and_total() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=2)

    summary = build_order_summary_line(order)

    assert f"#{order.id}" in summary
    assert "상태: 열림" in summary
    assert "항목 수: 1" in summary
    assert "합계: 7,000원" in summary


def test_handle_select_order_changes_current_order() -> None:
    store = KioskStore.with_default_menu()
    first_order = store.create_order()
    second_order = store.create_order()
    state = CLIState(current_order_id=first_order.id)

    handle_select_order(store, state, [str(second_order.id)])

    assert state.current_order_id == second_order.id

def test_handle_cancel_order_changes_status_to_canceled() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    state = CLIState(current_order_id=order.id)

    handle_cancel_order(store, state)

    assert order.status is OrderStatus.CANCELED