import pytest

from cafe_order_kiosk.cli import CLIState, handle_order
from cafe_order_kiosk.kiosk_store import KioskStore


def test_show_current_order_requires_selected_order(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = KioskStore.with_default_menu()
    state = CLIState()

    handle_order(store, state, ["조회"])

    output = capsys.readouterr().out
    assert "선택된 주문이 없습니다." in output


def test_show_current_order_prints_order_details(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = KioskStore.with_default_menu()
    state = CLIState()
    order = store.create_order(note="takeout")
    store.add_item(order.id, menu_item_id=1, quantity=2, options=["ice"])
    state.current_order_id = order.id

    handle_order(store, state, ["조회"])

    output = capsys.readouterr().out
    assert f"주문 #{order.id} (진행중)" in output
    assert "메모: takeout" in output
    assert "Americano [ice] x2 - 7,000" in output
    assert "합계: 7,000" in output


def test_show_current_order_clears_missing_order_id(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = KioskStore.with_default_menu()
    state = CLIState(current_order_id=999)

    handle_order(store, state, ["조회"])

    output = capsys.readouterr().out
    assert "주문을 찾을 수 없습니다." in output
    assert state.current_order_id is None
