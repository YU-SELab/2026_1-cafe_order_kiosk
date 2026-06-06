from __future__ import annotations

import shlex
from dataclasses import dataclass

from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.models import MenuItem, Order, OrderStatus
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
        elif command in {"알레르기", "allergy"}:
            # 변경: 알레르기 관련 명령어를 CLI 최상위 명령으로 연결했습니다.
            handle_allergy(store, state, args)
        elif command in {"주문", "order"}:
            handle_order(store, state, args)
        elif command in {"주문목록", "orders"}:
            handle_orders(store, args)
        elif command in {"결제", "pay"}:
            handle_pay(store, state, args)
        else:
            print("알 수 없는 명령입니다. '도움말'을 입력하세요.")

    print("종료합니다.")
    return 0


def print_help() -> None:
    print("명령어:")
    print("\t메뉴")
    print("\t알레르기 목록")  # 변경: 알레르기 성분 전체 조회 명령어를 안내합니다.
    print("\t알레르기 검색 <성분>")  # 변경: 특정 성분 포함 메뉴 검색 명령어를 안내합니다.
    print("\t알레르기 주문확인")  # 변경: 현재 주문의 알레르기 위험 성분 확인 명령어를 안내합니다.
    print("\t주문 생성 [메모]")
    print("\t주문 선택 <주문_id>")
    print("\t주문 추가 <메뉴_id> <수량> [옵션]")
    print("\t주문 삭제 <라인번호>")
    print("\t주문 조회")
    print("\t주문 취소")
    print("\t주문목록 목록 [진행중|결제완료|취소]")
    print("\t결제 <방법> [금액]")
    print("\t도움말")
    print("\t종료")


def handle_menu(store: KioskStore) -> None:
    print("메뉴:")
    for item in store.list_menu():
        description = f" - {item.description}" if item.description else ""
        # 변경: 메뉴 조회 시 알레르기 성분이 있으면 함께 보여주도록 출력 형식을 확장했습니다.
        allergen_text = format_allergens(item)
        print(
            f"\t{item.id}. {item.name} ({item.category}) - {format_money(item.price)}"
            f"{description}{allergen_text}"
        )


# 변경: 알레르기 목록/검색/주문확인을 처리하는 전용 핸들러를 추가했습니다.
def handle_allergy(store: KioskStore, state: CLIState, args: list[str]) -> None:
    if not args:
        print("알레르기 명령어: 목록, 검색 <성분>, 주문확인")
        return

    action, tail = args[0], args[1:]
    if action in {"목록", "list"}:
        allergens = store.list_allergens()
        if not allergens:
            print("등록된 알레르기 성분이 없습니다.")
            return
        print("등록된 알레르기 성분:")
        for allergen in allergens:
            print(f"\t- {allergen}")
    elif action in {"검색", "find"}:
        if not tail:
            print("사용법: 알레르기 검색 <성분>")
            return
        keyword = " ".join(tail).strip()
        matched_items = store.find_menu_by_allergen(keyword)
        if not matched_items:
            print(f"'{keyword}' 성분이 등록된 메뉴가 없습니다.")
            return
        print(f"'{keyword}' 성분 포함 메뉴:")
        for item in matched_items:
            print_menu_warning_line(item)
    elif action in {"주문확인", "check"}:
        if state.current_order_id is None:
            print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
            return
        try:
            summary = store.get_order_allergen_summary(state.current_order_id)
        except ValueError as exc:
            print(str(exc))
            return
        if not summary:
            print("현재 주문에는 등록된 알레르기 성분이 없습니다.")
            return
        print("현재 주문 알레르기 주의 성분:")
        for allergen, menu_names in summary.items():
            print(f"\t- {allergen}: {', '.join(menu_names)}")
    else:
        print("알 수 없는 알레르기 명령어입니다. 목록, 검색, 주문확인 중에서 선택하세요.")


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
        # 변경: 주문 추가 직후 해당 메뉴의 알레르기 성분을 즉시 경고합니다.
        print_added_item_allergy_warning(store, menu_id)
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
        # 변경: 주문 조회 시에도 전체 주문의 알레르기 주의 성분을 같이 보여줍니다.
        print_order_allergy_summary(store, order.id)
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
        print(f" #{order.id} {format_status(order.status)} - {format_money(order.total)}")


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


def print_order(order: Order) -> None:
    print(f"주문 #{order.id} ({format_status(order.status)})")
    if order.note:
        print(f"메모: {order.note}")
    if not order.items:
        print(" (비어 있음)")
        return

    for idx, item in enumerate(order.items, start=1):
        options = f" [{', '.join(item.options)}]" if item.options else ""
        print(
            f" {idx}. {item.name}{options} x{item.quantity}"
            f" - {format_money(item.line_total)}"
        )
    print(f"합계: {format_money(order.total)}")


# 변경: 메뉴 출력에서 알레르기 성분을 공통 포맷으로 보여주기 위한 헬퍼입니다.
def format_allergens(item: MenuItem) -> str:
    if not item.allergens:
        return ""
    return f" / 알레르기: {', '.join(item.allergens)}"


# 변경: 알레르기 검색 결과를 보기 좋게 출력하기 위한 헬퍼입니다.
def print_menu_warning_line(item: MenuItem) -> None:
    allergen_text = ", ".join(item.allergens) if item.allergens else "없음"
    print(f"\t{item.id}. {item.name} - {format_money(item.price)} / 성분: {allergen_text}")


# 변경: 주문 추가 직후 단일 메뉴의 알레르기 경고를 출력하는 헬퍼입니다.
def print_added_item_allergy_warning(store: KioskStore, menu_id: int) -> None:
    menu_item = store.get_menu_item(menu_id)
    if menu_item is None or not menu_item.allergens:
        return
    print(f"알레르기 주의: {', '.join(menu_item.allergens)} 성분이 포함된 메뉴입니다.")


# 변경: 현재 주문 전체에 포함된 알레르기 성분을 요약 출력하는 헬퍼입니다.
def print_order_allergy_summary(store: KioskStore, order_id: int) -> None:
    summary = store.get_order_allergen_summary(order_id)
    if not summary:
        return
    print("알레르기 주의:")
    for allergen, menu_names in summary.items():
        print(f" - {allergen}: {', '.join(menu_names)}")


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