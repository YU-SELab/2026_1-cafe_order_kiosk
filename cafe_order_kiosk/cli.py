from __future__ import annotations

import shlex
from dataclasses import dataclass

from cafe_order_kiosk.models import OrderStatus
from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.utils import format_money


@dataclass
class CLIState:
    current_order_id: int | None = None


def run_cli() -> int:
    store = KioskStore.with_default_menu()
    state = CLIState()

    print("카페 주문 키오스크")
    print("명령어 목록은 '도움말'을 입력하세요. 가격은 원 단위 정수입니다.")

    while True:
        try:
            raw = input("kiosk> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not raw:
            continue

        try:
            tokens = shlex.split(raw)
        except ValueError:
            print("입력 형식이 올바르지 않습니다. 따옴표가 닫혔는지 확인하세요.")
            print('예시: 주문 생성 "테이크아웃 요청"')
            print()
            continue

        command, args = tokens[0], tokens[1:]

        if command in {"종료", "끝", "quit", "exit"}:
            break
        elif command in {"도움말", "help"}:
            print_help()
        elif command in {"메뉴", "menu"}:
            handle_menu(store)
        elif command in {"주문", "order"}:
            handle_order(store, state, args)
        elif command in {"주문목록", "orders"}:
            handle_orders(store, args)
        elif command in {"결제", "pay"}:
            handle_pay(store, state, args)
        else:
            print(f"알 수 없는 명령입니다: {command}")
            print("사용 가능한 명령어를 확인하려면 '도움말'을 입력하세요.")
            print("예시: 주문 추가 1 2")

        print()

    print("종료합니다.")
    return 0


def print_help() -> None:
    print("명령어:")
    print("\t메뉴")
    print("\t주문 생성 [메모]")
    print("\t주문 선택 주문번호")
    print("\t주문 추가 메뉴번호 수량")
    print("\t주문 삭제 항목번호")
    print("\t주문 조회")
    print("\t주문 취소")
    print("\t주문목록 목록 [진행중|결제완료|취소]")
    print("\t결제 결제방법 [금액]")
    print("\t도움말")
    print("\t종료")


def handle_menu(store: KioskStore) -> None:
    print("메뉴:")
    for item in store.list_menu():
        description = f" - {item.description}" if item.description else ""
        print(
            f"\t{item.id}. {item.name} ({item.category}) - {format_money(item.price)}"
            f"{description}"
        )


def handle_order(store: KioskStore, state: CLIState, args: list[str]) -> None:
    if not args:
        print("주문 명령어가 입력되지 않았습니다.")
        print("사용 가능한 주문 명령어: 생성, 선택, 추가, 삭제, 조회, 취소")
        print("예시: 주문 생성")
        print("예시: 주문 추가 1 2")
        print("예시: 주문 조회")
        return

    action, tail = args[0], args[1:]

    if action in {"생성", "new"}:
        note = " ".join(tail).strip() if tail else None
        order = store.create_order(note=note)
        state.current_order_id = order.id
        print(f"주문 #{order.id}번이 생성되었습니다.")

    elif action in {"선택", "select"}:
        order_id = parse_int_arg(tail, "order_id")
        if order_id is None:
            print_usage("주문 선택")
            return

        order = store.get_order(order_id)
        if order is None:
            print("주문을 찾을 수 없습니다.")
            print("예시: 주문 선택 1")
            return

        state.current_order_id = order.id
        print(f"주문 #{order.id}번을 선택했습니다.")

    elif action in {"추가", "add"}:
        if state.current_order_id is None:
            print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
            return

        if len(tail) < 2:
            print("주문 추가에 필요한 값이 부족합니다.")
            print_usage("주문 추가")
            return

        menu_id = parse_int_arg(tail[:1], "menu_id")
        if menu_id is None:
            print_usage("주문 추가")
            return

        quantity = parse_int_arg(tail[1:2], "qty")
        if quantity is None:
            print_usage("주문 추가")
            return

        options_text = " ".join(tail[2:]).strip()
        options = (
            [option.strip() for option in options_text.split(",") if option.strip()]
            if options_text
            else []
        )

        try:
            store.add_item(state.current_order_id, menu_id, quantity, options)
        except ValueError as exc:
            print(format_store_error(exc))
            return

        print("항목이 추가되었습니다.")

    elif action in {"삭제", "remove"}:
        if state.current_order_id is None:
            print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
            return

        line_index = parse_int_arg(tail, "line_index")
        if line_index is None:
            print_usage("주문 삭제")
            return

        try:
            store.remove_item(state.current_order_id, line_index)
        except ValueError as exc:
            print(format_store_error(exc))
            return

        print("항목이 삭제되었습니다.")

    elif action in {"조회", "show"}:
        if state.current_order_id is None:
            print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
            return

        order = store.get_order(state.current_order_id)
        if order is None:
            print("주문을 찾을 수 없습니다.")
            return

        print_order(order)

    elif action in {"취소", "cancel"}:
        if state.current_order_id is None:
            print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
            return

        try:
            order = store.cancel_order(state.current_order_id)
        except ValueError as exc:
            print(format_store_error(exc))
            return

        print(f"주문 #{order.id}번이 취소되었습니다.")

    else:
        print(f"알 수 없는 주문 명령어입니다: {action}")
        print("사용 가능한 주문 명령어: 생성, 선택, 추가, 삭제, 조회, 취소")
        print("예시: 주문 추가 1 2")


def handle_orders(store: KioskStore, args: list[str]) -> None:
    if not args or args[0] not in {"list", "목록"}:
        print("주문목록 명령어 형식이 올바르지 않습니다.")
        print_usage("주문목록")
        return

    status = None
    if len(args) > 1:
        status = parse_status(args[1])
        if status is None:
            print("예시: 주문목록 목록 결제완료")
            return

    orders = store.list_orders(status)
    if not orders:
        print("주문이 없습니다.")
        return

    for order in orders:
        print(
            f"  #{order.id} {format_status(order.status)} - {format_money(order.total)}"
        )


def handle_pay(store: KioskStore, state: CLIState, args: list[str]) -> None:
    if state.current_order_id is None:
        print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
        return

    if not args:
        print("결제 방법이 입력되지 않았습니다.")
        print_usage("결제")
        return

    method = args[0]
    amount = None
    if len(args) > 1:
        amount = parse_int_arg(args[1:2], "amount")
        if amount is None:
            print_usage("결제")
            return

    order = store.get_order(state.current_order_id)
    if order is None:
        print("주문을 찾을 수 없습니다.")
        return

    if amount is None:
        amount = order.total

    try:
        store.pay_order(order.id, method, amount)
    except ValueError as exc:
        print(format_store_error(exc))
        return

    print(f"주문 #{order.id}번 결제 완료 ({method}).")


def print_order(order) -> None:
    print(f"주문 #{order.id} ({format_status(order.status)})")

    if order.note:
        print(f"메모: {order.note}")

    if not order.items:
        print("  (비어 있음)")
        return

    for idx, item in enumerate(order.items, start=1):
        options = f" [{', '.join(item.options)}]" if item.options else ""
        print(
            f"  {idx}. {item.name}{options} x{item.quantity}"
            f" - {format_money(item.line_total)}"
        )

    print(f"합계: {format_money(order.total)}")


def parse_int_arg(args: list[str], name: str) -> int | None:
    display_name = get_argument_display_name(name)

    if not args:
        missing_particle = get_missing_particle(name)
        print(f"{display_name}{missing_particle} 입력되지 않았습니다.")
        return None

    try:
        return int(args[0])
    except ValueError:
        number_particle = get_number_particle(name)
        print(f"{display_name}{number_particle} 숫자로 입력해야 합니다.")
        return None


def parse_status(raw: str) -> OrderStatus | None:
    normalized = raw.lower()
    status_map = {
        "open": OrderStatus.OPEN,
        "paid": OrderStatus.PAID,
        "canceled": OrderStatus.CANCELED,
        "진행중": OrderStatus.OPEN,
        "결제완료": OrderStatus.PAID,
        "취소": OrderStatus.CANCELED,
    }

    status = status_map.get(normalized)
    if status is None:
        print("잘못된 상태입니다. 진행중, 결제완료, 취소 중에서 선택하세요.")

    return status


def print_usage(command: str) -> None:
    """명령어별 입력 형식과 예시를 출력한다."""

    usage_map = {
        "주문 선택": (
            "입력 형식: 주문 선택 주문번호",
            "예시: 주문 선택 1",
            "설명: 1번 주문을 현재 주문으로 선택합니다.",
        ),
        "주문 추가": (
            "입력 형식: 주문 추가 메뉴번호 수량",
            "예시: 주문 추가 1 2",
            "설명: 1번 메뉴를 2개 주문에 추가합니다.",
        ),
        "주문 삭제": (
            "입력 형식: 주문 삭제 항목번호",
            "예시: 주문 삭제 1",
            "설명: 주문 조회에서 보이는 1번 항목을 삭제합니다.",
        ),
        "주문목록": (
            "입력 형식: 주문목록 목록 [상태]",
            "예시: 주문목록 목록",
            "예시: 주문목록 목록 진행중",
            "설명: 상태는 진행중, 결제완료, 취소 중 하나를 입력할 수 있습니다.",
        ),
        "결제": (
            "입력 형식: 결제 결제방법 [금액]",
            "예시: 결제 카드",
            "예시: 결제 현금 7000",
            "설명: 금액을 생략하면 주문 합계로 결제합니다.",
        ),
    }

    usage = usage_map.get(command)
    if usage is None:
        print("사용 가능한 명령어를 확인하려면 '도움말'을 입력하세요.")
        return

    for line in usage:
        print(line)


def get_argument_display_name(name: str) -> str:
    """내부 인자 이름을 사용자에게 보여줄 이름으로 변환한다."""

    name_map = {
        "order_id": "주문 번호",
        "menu_id": "메뉴 번호",
        "qty": "수량",
        "line_index": "항목 번호",
        "amount": "결제 금액",
    }

    return name_map.get(name, name)


def get_missing_particle(name: str) -> str:
    """값이 입력되지 않았을 때 사용할 조사를 반환한다."""

    particle_map = {
        "order_id": "가",
        "menu_id": "가",
        "qty": "이",
        "line_index": "가",
        "amount": "이",
    }

    return particle_map.get(name, "이")


def get_number_particle(name: str) -> str:
    """숫자 입력 오류일 때 사용할 조사를 반환한다."""

    particle_map = {
        "order_id": "는",
        "menu_id": "는",
        "qty": "은",
        "line_index": "는",
        "amount": "은",
    }

    return particle_map.get(name, "은")


def format_store_error(error: ValueError) -> str:
    """내부 예외 메시지를 사용자에게 보여줄 안내 문구로 변환한다."""

    error_message = str(error)
    error_map = {
        "Order is not open": "진행 중인 주문에서만 사용할 수 있는 명령입니다.",
        "Quantity must be at least 1": "수량은 1 이상으로 입력해야 합니다.",
        "Menu item not found": "존재하지 않는 메뉴입니다. '메뉴' 명령어로 메뉴 번호를 확인하세요.",
        "Menu item is not available": "현재 주문할 수 없는 메뉴입니다.",
        "Line item not found": "삭제할 항목 번호를 찾을 수 없습니다. '주문 조회'로 항목 번호를 확인하세요.",
        "Paid order cannot be canceled": "이미 결제된 주문은 취소할 수 없습니다.",
        "Order has no items": "주문 항목이 없습니다. 먼저 '주문 추가 메뉴번호 수량'을 사용하세요.",
        "Payment amount does not match total": "결제 금액이 주문 합계와 일치하지 않습니다. '주문 조회'로 합계를 확인하세요.",
        "Order not found": "주문을 찾을 수 없습니다.",
    }

    return error_map.get(error_message, error_message)


def format_status(status: OrderStatus) -> str:
    status_map = {
        OrderStatus.OPEN: "진행중",
        OrderStatus.PAID: "결제완료",
        OrderStatus.CANCELED: "취소",
    }

    return status_map.get(status, status.value)