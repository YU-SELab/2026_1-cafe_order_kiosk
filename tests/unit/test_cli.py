from __future__ import annotations

import pytest

from cafe_order_kiosk.cli import (
    CLIState,
    handle_order,
    handle_orders,
    handle_pay,
    parse_int_arg,
    parse_status,
)
from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.models import OrderStatus


# CLI 루프를 거치지 않고도 명령별 출력과 상태 변화를 고정합니다.
def test_parse_int_arg_reports_missing_and_invalid_values(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert parse_int_arg([], "menu_id") is None
    assert "필수 값이 없습니다: menu_id" in capsys.readouterr().out

    assert parse_int_arg(["abc"], "menu_id") is None
    assert "잘못된 값: menu_id" in capsys.readouterr().out

    assert parse_int_arg(["3"], "menu_id") == 3
    assert capsys.readouterr().out == ""


# 사용자에게 보이는 한국어 상태명과 내부용 영어 상태값을 같은 규칙으로 처리합니다.
def test_parse_status_accepts_korean_and_english_values(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert parse_status("진행중") is OrderStatus.OPEN
    assert parse_status("PAID") is OrderStatus.PAID
    assert parse_status("취소") is OrderStatus.CANCELED
    assert capsys.readouterr().out == ""


def test_parse_status_reports_unknown_status(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert parse_status("done") is None

    assert "잘못된 상태입니다" in capsys.readouterr().out


# 주문 요약 출력은 메모, 옵션, 합계가 함께 깨지기 쉬워 전체 흐름으로 검증합니다.
def test_handle_order_create_add_and_show(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = KioskStore.with_default_menu()
    state = CLIState()

    handle_order(store, state, ["생성", "테이크아웃"])
    assert state.current_order_id == 1
    assert "주문 #1가 생성되었습니다." in capsys.readouterr().out

    handle_order(store, state, ["추가", "1", "2", "ice, extra shot"])
    assert "항목이 추가되었습니다." in capsys.readouterr().out

    handle_order(store, state, ["조회"])
    output = capsys.readouterr().out
    assert "주문 #1 (진행중)" in output
    assert "메모: 테이크아웃" in output
    assert "Americano [ice, extra shot] x2 - 7,000" in output
    assert "합계: 7,000" in output


# 선택된 주문이 없을 때 항목 추가가 조용히 무시되지 않도록 막습니다.
def test_handle_order_add_requires_selected_order(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = KioskStore.with_default_menu()

    handle_order(store, CLIState(), ["추가", "1", "1"])

    assert "선택된 주문이 없습니다" in capsys.readouterr().out


def test_handle_order_add_reports_store_errors(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = KioskStore.with_default_menu()
    state = CLIState(current_order_id=store.create_order().id)

    handle_order(store, state, ["추가", "999", "1"])

    assert "Menu item not found" in capsys.readouterr().out


def test_handle_order_remove_item(capsys: pytest.CaptureFixture[str]) -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)
    state = CLIState(current_order_id=order.id)

    handle_order(store, state, ["삭제", "1"])

    assert "항목이 삭제되었습니다." in capsys.readouterr().out
    assert order.items == []


# 주문 목록은 전체 조회와 상태 필터 조회가 같은 출력 형식을 유지해야 합니다.
def test_handle_orders_lists_and_filters_orders(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = KioskStore.with_default_menu()
    open_order = store.create_order()
    paid_order = store.create_order()
    store.add_item(paid_order.id, menu_item_id=1, quantity=1)
    store.pay_order(paid_order.id, method="card", amount=3500)

    handle_orders(store, ["목록"])
    output = capsys.readouterr().out
    assert f"#{open_order.id} 진행중 - 0" in output
    assert f"#{paid_order.id} 결제완료 - 3,500" in output

    handle_orders(store, ["목록", "결제완료"])
    output = capsys.readouterr().out
    assert f"#{open_order.id} 진행중" not in output
    assert f"#{paid_order.id} 결제완료 - 3,500" in output


def test_handle_orders_reports_empty_result(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = KioskStore.with_default_menu()

    handle_orders(store, ["목록", "취소"])

    assert "주문이 없습니다." in capsys.readouterr().out


# 금액을 생략한 결제는 선택된 주문 총액으로 정확히 처리되어야 합니다.
def test_handle_pay_uses_order_total_when_amount_is_omitted(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=2, quantity=1)
    state = CLIState(current_order_id=order.id)

    handle_pay(store, state, ["card"])

    assert "주문 #1 결제 완료 (card)." in capsys.readouterr().out
    assert order.status is OrderStatus.PAID
    assert order.payment is not None
    assert order.payment.amount == 4000


def test_handle_pay_reports_amount_mismatch(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)
    state = CLIState(current_order_id=order.id)

    handle_pay(store, state, ["cash", "1000"])

    assert "Payment amount does not match total" in capsys.readouterr().out
