from pytest import CaptureFixture

from cafe_order_kiosk.cli import CLIState, handle_order
from cafe_order_kiosk.kiosk_store import KioskStore


def test_select_order_by_note(capsys: CaptureFixture[str]) -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order(note="takeout latte")
    store.create_order(note="dine in")
    state = CLIState()

    handle_order(store, state, ["선택", "latte"])

    assert state.current_order_id == order.id
    assert f"주문 #{order.id}를 선택했습니다." in capsys.readouterr().out
