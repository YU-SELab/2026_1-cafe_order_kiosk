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

        tokens = shlex.split(raw)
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
        elif command in {"통계", "stats"}:
            handle_statistics(store, args)
        elif command == "메뉴추가":
            handle_add_menu(store, args)
        elif command == "메뉴수정":
            handle_update_menu(store, args)
        elif command == "메뉴삭제":
            handle_delete_menu(store, args)
        elif command == "메뉴복구":
            handle_restore_menu(store, args)
        elif command in {"관리메뉴", "all-menu"}:
            handle_all_menu(store)
        else:
            print("알 수 없는 명령입니다. '도움말'을 입력하세요.")
    print("종료합니다.")
    return 0


def print_help() -> None:
    print("명령어:")
    print("\t메뉴")
    print("\t관리메뉴")
    print("\t메뉴추가 <이름> <가격> [카테고리] [설명]")
    print("\t메뉴수정 <id> <이름> <가격> [카테고리] [설명]")
    print("\t메뉴삭제 <id>")
    print("\t메뉴복구 <id>")
    print("\t주문 생성 [메모]")
    print("\t주문 선택 <주문_id>")
    print("\t주문 추가 <메뉴_id> <수량> [옵션]")
    print("\t주문 삭제 <라인번호>")
    print("\t주문 조회")
    print("\t주문 취소")
    print("\t주문목록 목록 [진행중|결제완료|취소]")
    print("\t결제 <방법> [금액]")
    print("\t통계 인기메뉴")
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
        print("주문 명령어: 생성, 선택, 추가, 삭제, 조회, 취소")
        return

    action, tail = args[0], args[1:]

    if action in {"생성", "new"}:
        note = " ".join(tail).strip() if tail else None
        order = store.create_order(note=note)
        state.current_order_id = order.id
        print(f"주문 #{order.id}가 생성되었습니다.")
    elif action in {"선택", "select"}:
        order_id = parse_int_arg(tail, "order_id")
        if order_id is None:
            return
        order = store.get_order(order_id)
        if order is None:
            print("주문을 찾을 수 없습니다.")
            return
        state.current_order_id = order.id
        print(f"주문 #{order.id}를 선택했습니다.")
    elif action in {"추가", "add"}:
        if state.current_order_id is None:
            print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
            return
        if len(tail) < 2:
            print("사용법: 주문 추가 <메뉴_id> <수량> [옵션]")
            return
        menu_id = parse_int_arg(tail[:1], "menu_id")
        quantity = parse_int_arg(tail[1:2], "qty")
        if menu_id is None or quantity is None:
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
            print(str(exc))
            return
        print("항목이 추가되었습니다.")
    elif action in {"삭제", "remove"}:
        if state.current_order_id is None:
            print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
            return
        line_index = parse_int_arg(tail, "line_index")
        if line_index is None:
            return
        try:
            store.remove_item(state.current_order_id, line_index)
        except ValueError as exc:
            print(str(exc))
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
            print(str(exc))
            return
        print(f"주문 #{order.id}가 취소되었습니다.")
    else:
        print("알 수 없는 주문 명령어입니다.")


def handle_orders(store: KioskStore, args: list[str]) -> None:
    if not args or args[0] not in {"list", "목록"}:
        print("사용법: 주문목록 목록 [진행중|결제완료|취소]")
        return

    status = None
    if len(args) > 1:
        status = parse_status(args[1])
        if status is None:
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
        print("사용법: 결제 <방법> [금액]")
        return

    method = args[0]
    amount = None
    if len(args) > 1:
        amount = parse_int_arg(args[1:2], "amount")
        if amount is None:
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
        print(str(exc))
        return

    print(f"주문 #{order.id} 결제 완료 ({method}).")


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
    if not args:
        print(f"필수 값이 없습니다: {name}")
        return None
    try:
        return int(args[0])
    except ValueError:
        print(f"잘못된 값: {name}")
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

def format_status(status: OrderStatus) -> str:
    status_map = {
        OrderStatus.OPEN: "진행중",
        OrderStatus.PAID: "결제완료",
        OrderStatus.CANCELED: "취소",
    }
    return status_map.get(status, status.value)

def handle_statistics(store: KioskStore, args: list[str],) -> None:
    if args != ["인기메뉴"]:
        print("사용법: 통계 인기메뉴")
        return
    statistics = store.get_popular_menu_statistics()
    if not statistics:
        print("결제 완료된 주문이 없습니다.")
        return
    print("=== 인기 메뉴 순위 ===")
    for rank, (menu_name, quantity) in enumerate(statistics, start=1,):
        print( f"{rank}위. "f"{menu_name} - "f"{quantity}개 판매")

# 메뉴 이름과 가격은 필수 입력값
def handle_add_menu(store: KioskStore, args: list[str]) -> None:
    if len(args) < 2:
        print("사용법: 메뉴추가 <이름> <가격> [카테고리] [설명]")
        return

    name = args[0]

    price = parse_int_arg(args[1:2], "price")
    if price is None:
        return

    category = args[2] if len(args) >= 3 else None
    description = " ".join(args[3:]) if len(args) >= 4 else None

    try:
        menu_item = store.add_menu_item(
            name=name,
            price=price,
            category=category,
            description=description,
        )

        print(
            f"메뉴 추가 완료: "
            f"{menu_item.id}. "
            f"{menu_item.name} "
            f"({format_money(menu_item.price)})"
        )

    except ValueError as exc:
        print(str(exc))

# 수정 대상 메뉴 ID가 존재하는지 확인한다.
def handle_update_menu(store: KioskStore, args: list[str]) -> None:
    if len(args) < 3:
        print("사용법: 메뉴수정 <id> <이름> <가격> [카테고리] [설명]")
        return

    menu_id = parse_int_arg(args[:1], "menu_id")
    if menu_id is None:
        return

    name = args[1]

    price = parse_int_arg(args[2:3], "price")
    if price is None:
        return

    category = args[3] if len(args) >= 4 else None
    description = " ".join(args[4:]) if len(args) >= 5 else None

    try:
        menu_item = store.update_menu_item(
            menu_id=menu_id,
            name=name,
            price=price,
            category=category,
            description=description,
        )

        print(
            f"메뉴 수정 완료: "
            f"{menu_item.id}. "
            f"{menu_item.name} "
            f"({format_money(menu_item.price)})"
        )

    except ValueError as exc:
        print(str(exc))

# 메뉴를 실제 삭제하지 않고 판매 중지 처리한다.
def handle_delete_menu(store: KioskStore, args: list[str]) -> None:
    menu_id = parse_int_arg(args, "menu_id")

    if menu_id is None:
        return

    try:
        menu_item = store.delete_menu_item(menu_id)

        print(
            f"메뉴 삭제 완료: "
            f"{menu_item.id}. "
            f"{menu_item.name}"
        )

    except ValueError as exc:
        print(str(exc))

# 판매 중지된 메뉴를 다시 활성화한다.
def handle_restore_menu(store: KioskStore, args: list[str]) -> None:
    menu_id = parse_int_arg(args, "menu_id")

    if menu_id is None:
        return

    try:
        menu_item = store.restore_menu_item(menu_id)

        print(
            f"메뉴 복구 완료: "
            f"{menu_item.id}. "
            f"{menu_item.name}"
        )

    except ValueError as exc:
        print(str(exc))

# 관리자용 메뉴 조회 삭제된 메뉴까지 포함하여 출력한다.
def handle_all_menu(store: KioskStore) -> None:
    print("관리메뉴:")
    for item in store.list_menu(False):
        description = f" - {item.description}" if item.description else ""
        status = "판매중" if item.is_available else "삭제됨"

        print(
            f"\t{item.id}. {item.name} ({item.category}) - {format_money(item.price)}"
            f"{description} [{status}]"
        )
