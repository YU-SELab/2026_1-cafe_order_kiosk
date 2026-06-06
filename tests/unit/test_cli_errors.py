from _pytest.capture import CaptureFixture

from cafe_order_kiosk.cli import CLIState, handle_order, handle_pay, parse_int_arg
from cafe_order_kiosk.kiosk_store import KioskStore


def test_parse_int_arg_describes_expected_number(capsys: CaptureFixture[str]) -> None:
    result = parse_int_arg(["abc"], "menu_id")

    assert result is None
    assert "메뉴 ID: 숫자로 입력해주세요. 입력값: abc" in capsys.readouterr().out


def test_add_unknown_menu_prints_friendly_hint(capsys: CaptureFixture[str]) -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    state = CLIState(current_order_id=order.id)

    handle_order(store, state, ["추가", "999", "1"])

    output = capsys.readouterr().out
    assert "오류: 해당 메뉴 ID를 찾을 수 없습니다." in output
    assert "'메뉴'를 입력해 메뉴 번호를 확인하세요." in output


def test_add_zero_quantity_prints_friendly_hint(capsys: CaptureFixture[str]) -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    state = CLIState(current_order_id=order.id)

    handle_order(store, state, ["추가", "1", "0"])

    assert "오류: 수량은 1 이상이어야 합니다." in capsys.readouterr().out


def test_payment_amount_mismatch_prints_friendly_hint(
    capsys: CaptureFixture[str],
) -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)
    state = CLIState(current_order_id=order.id)

    handle_pay(store, state, ["카드", "1000"])

    output = capsys.readouterr().out
    assert "오류: 결제 금액이 주문 합계와 다릅니다." in output
    assert "금액을 생략하면 합계 금액으로 결제됩니다." in output
