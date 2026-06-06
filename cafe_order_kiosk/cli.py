from __future__ import annotations

import shlex
from dataclasses import dataclass

from cafe_order_kiosk.models import MenuItem, OrderStatus
from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.utils import format_money

#  관리자 기본 비밀번호를 상수로 정의
ADMIN_PASSWORD = "1234"


@dataclass
class CLIState:
    current_order_id: int | None = None

    #  실행 중 변경 가능한 관리자 비밀번호를 상태값으로 저장
    admin_password: str = ADMIN_PASSWORD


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

        #  일반 화면에서 관리자 화면으로 진입하는 명령 처리
        elif command in {"관리", "admin"}:
            handle_admin(store, state)
        else:
            print("알 수 없는 명령입니다. '도움말'을 입력하세요.")

    print("종료합니다.")
    return 0


def print_help() -> None:
    print("명령어:")
    print("\t메뉴")
    print("\t주문 생성 [메모]")
    print("\t주문 선택 <주문_id>")
    print("\t주문 추가 <메뉴_id> <수량> [옵션]")
    print("\t주문 삭제 <라인번호>")
    print("\t주문 조회")
    print("\t주문 취소")
    print("\t주문목록 목록 [진행중|결제완료|취소]")
    print("\t결제 <방법> [금액]")

    #  일반 사용자 도움말에는 관리자 진입 명령만 표시
    print("\t관리")
    print("\t도움말")
    print("\t종료")


#  관리자 화면에서만 출력되는 관리자 전용 도움말
def print_admin_help() -> None:
    print("관리자 명령어:")
    print("\t메뉴 추가")
    print("\t수정")
    print("\t삭제")
    print("\t품절처리")
    print("\t비밀번호 변경")
    print("\t도움말")
    print("\t돌아가기")


def handle_menu(store: KioskStore) -> None:
    print("메뉴:")

    #  품절 메뉴도 목록에 표시하기 위해 only_available=False 사용
    for item in store.list_menu(only_available=False):
        print_menu_item(item, indent="\t")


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


#  관리자 화면 기능을 처리하는 함수
def handle_admin(store: KioskStore, state: CLIState) -> None:
    password = read_password("관리자 비밀번호: ")

    #  현재 저장된 관리자 비밀번호와 입력값 비교
    if password != state.admin_password:
        print("비밀번호가 일치하지 않습니다.")
        return

    print("관리자 화면입니다.")
    print("관리자 명령어는 '도움말'을 입력하세요.")

    while True:
        try:
            raw = input("admin> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return

        if not raw:
            continue

        #  띄어쓰기 차이 때문에 명령이 인식되지 않는 문제를 줄이기 위해 공백 제거
        command = raw.replace(" ", "").lower()

        if command in {"돌아가기", "back", "exit"}:
            print("관리자 화면을 종료합니다.")
            return

        elif command in {"도움말", "help"}:
            print_admin_help()

        elif command in {"메뉴추가", "추가", "add"}:
            handle_admin_add_menu(store)

        elif command in {"메뉴수정", "수정", "edit"}:
            handle_admin_edit_menu(store)

        elif command in {"메뉴삭제", "삭제", "delete"}:
            handle_admin_delete_menu(store)

        elif command in {"품절처리", "soldout"}:
            handle_admin_sold_out(store)

        elif command in {
            "비밀번호변경",
            "비밀변경",
            "비번변경",
            "password",
            "changepassword",
        }:
            handle_admin_change_password(state)

        else:
            print("알 수 없는 관리자 명령입니다. '도움말'을 입력하세요.")


#  관리자 비밀번호를 실행 중에 변경하는 함수
def handle_admin_change_password(state: CLIState) -> None:
    current_password = read_password("현재 비밀번호: ")

    if current_password != state.admin_password:
        print("현재 비밀번호가 일치하지 않습니다.")
        return

    new_password = read_password("새 비밀번호: ").strip()

    if not new_password:
        print("새 비밀번호는 비워둘 수 없습니다.")
        return

    confirm_password = read_password("새 비밀번호 확인: ").strip()

    if new_password != confirm_password:
        print("새 비밀번호가 서로 일치하지 않습니다.")
        return

    #  CLIState에 저장된 관리자 비밀번호를 새 비밀번호로 변경
    state.admin_password = new_password
    print("관리자 비밀번호가 변경되었습니다.")


#  관리자 화면에서 새 메뉴를 등록하는 함수
def handle_admin_add_menu(store: KioskStore) -> None:
    print("메뉴 추가")

    menu_id = prompt_int("메뉴 번호: ", min_value=1)
    if menu_id is None:
        return

    name = prompt_required_text("메뉴명: ")
    if name is None:
        return

    category = input("종류: ").strip() or None

    price = prompt_int("가격: ", min_value=0)
    if price is None:
        return

    #  수량을 비워두면 수량 제한 없는 메뉴로 처리
    stock_quantity = prompt_optional_stock("수량(비우면 수량 제한 없음): ")
    if stock_quantity == "__INVALID__":
        return

    try:
        item = store.add_menu_item(
            MenuItem(
                id=menu_id,
                name=name,
                price=price,
                category=category,
                stock_quantity=stock_quantity,
            )
        )
    except ValueError as exc:
        print(str(exc))
        return

    print(f"메뉴가 추가되었습니다: {item.id}. {item.name}")


#  관리자 화면에서 기존 메뉴 정보를 수정하는 함수
def handle_admin_edit_menu(store: KioskStore) -> None:
    print_admin_menu(store)

    menu_id = prompt_int("수정할 메뉴 번호: ", min_value=1)
    if menu_id is None:
        return

    item = store.get_menu_item(menu_id)
    if item is None:
        print("메뉴를 찾을 수 없습니다.")
        return

    print("값을 입력하지 않으면 기존 값을 유지합니다.")

    name = input(f"메뉴명({item.name}): ").strip() or item.name

    category_input = input(f"종류({item.category or '없음'}): ").strip()
    category = category_input if category_input else item.category

    price_input = input(f"가격({item.price}): ").strip()

    if price_input:
        price = parse_int_text(price_input, "price", min_value=0)
        if price is None:
            return
    else:
        price = item.price

    current_stock = (
        "수량 제한 없음"
        if item.stock_quantity is None
        else str(item.stock_quantity)
    )

    stock_input = input(
        f"수량({current_stock}, 빈칸=기존 유지, '무제한'=수량 제한 없음): "
    ).strip()

    #  메뉴 수정 시 빈칸은 기존 수량 유지, 무제한은 수량 제한 없음으로 처리
    if not stock_input:
        stock_quantity = item.stock_quantity
    elif stock_input in {"무제한", "none", "None", "unlimited", "Unlimited"}:
        stock_quantity = None
    else:
        stock_quantity = parse_int_text(
            stock_input,
            "stock_quantity",
            min_value=0,
        )
        if stock_quantity is None:
            return

    try:
        updated = store.update_menu_item(
            menu_id,
            name=name,
            price=price,
            category=category,
            stock_quantity=stock_quantity,
        )
    except ValueError as exc:
        print(str(exc))
        return

    print(f"메뉴가 수정되었습니다: {updated.id}. {updated.name}")


#  관리자 화면에서 메뉴를 삭제하는 함수
def handle_admin_delete_menu(store: KioskStore) -> None:
    print_admin_menu(store)

    menu_id = prompt_int("삭제할 메뉴 번호: ", min_value=1)
    if menu_id is None:
        return

    try:
        item = store.delete_menu_item(menu_id)
    except ValueError as exc:
        print(str(exc))
        return

    print(f"메뉴가 삭제되었습니다: {item.id}. {item.name}")


#  관리자 화면에서 메뉴 품절 상태를 변경하는 함수
def handle_admin_sold_out(store: KioskStore) -> None:
    print_admin_menu(store)

    menu_id = prompt_int("품절 처리할 메뉴 번호: ", min_value=1)
    if menu_id is None:
        return

    item = store.get_menu_item(menu_id)
    if item is None:
        print("메뉴를 찾을 수 없습니다.")
        return

    #  이미 품절인 메뉴는 조건에 따라 품절 해제 여부를 확인
    if item.is_sold_out:
        if item.stock_quantity == 0:
            print("남은 수량이 없어 품절을 해제할 수 없습니다.")
            return

        if confirm("현재 품절 상태입니다. 품절을 해제하겠습니까? (y/n): "):
            try:
                store.set_menu_sold_out(menu_id, False)
            except ValueError as exc:
                print(str(exc))
                return

            print("품절이 해제되었습니다.")
        else:
            print("품절 상태를 유지합니다.")

        return

    #  품절이 아닌 메뉴는 남은 수량과 관계없이 수동 품절 처리 가능
    if confirm("품절 상태가 아닙니다. 품절 처리하겠습니까? (y/n): "):
        try:
            store.set_menu_sold_out(menu_id, True)
        except ValueError as exc:
            print(str(exc))
            return

        print("품절 처리되었습니다.")
    else:
        print("품절 처리하지 않았습니다.")


#  관리자 기능에서 사용할 현재 메뉴 목록 출력 함수
def print_admin_menu(store: KioskStore) -> None:
    print("현재 메뉴 목록:")

    for item in store.list_menu(only_available=False):
        print_menu_item(item, indent="\t", include_stock=True)


#  메뉴 목록 출력 형식을 공통으로 처리하는 함수
def print_menu_item(
    item: MenuItem,
    *,
    indent: str = "",
    include_stock: bool = False,
) -> None:
    #  품절 메뉴는 메뉴명 옆에 '(품절)' 표시
    name = f"{item.name} (품절)" if item.is_sold_out else item.name
    category = item.category or "미분류"
    description = f" - {item.description}" if item.description else ""

    if include_stock:
        stock = (
            "수량 제한 없음"
            if item.stock_quantity is None
            else f"남은 수량: {item.stock_quantity}"
        )

        print(
            f"{indent}{item.id}. {name} ({category}) - {format_money(item.price)}"
            f" / {stock}{description}"
        )
    else:
        stock = (
            ""
            if item.stock_quantity is None
            else f" / 남은 수량: {item.stock_quantity}"
        )

        print(
            f"{indent}{item.id}. {name} ({category}) - {format_money(item.price)}"
            f"{stock}{description}"
        )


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


#  비밀번호 입력을 처리하는 보조 함수
def read_password(prompt: str) -> str:
    return input(prompt)


#  필수 문자열 입력을 처리하는 보조 함수
def prompt_required_text(prompt: str) -> str | None:
    value = input(prompt).strip()

    if not value:
        print("필수 값을 입력해야 합니다.")
        return None

    return value


#  정수 입력을 처리하는 보조 함수
def prompt_int(prompt: str, *, min_value: int | None = None) -> int | None:
    raw = input(prompt).strip()
    return parse_int_text(raw, prompt.strip(": "), min_value=min_value)


#  메뉴 수량 입력을 처리하고 빈칸이면 수량 제한 없음으로 반환
def prompt_optional_stock(prompt: str) -> int | None | str:
    raw = input(prompt).strip()

    if not raw:
        return None

    value = parse_int_text(raw, "stock_quantity", min_value=0)

    if value is None:
        return "__INVALID__"

    return value


#  y/n 형태의 확인 입력을 처리하는 보조 함수
def confirm(prompt: str) -> bool:
    answer = input(prompt).strip().lower()
    return answer in {"y", "yes", "예", "네", "ㅇ", "ㅖ"}


#  기존 정수 인자 파싱 함수가 parse_int_text를 재사용하도록 변경
def parse_int_arg(args: list[str], name: str) -> int | None:
    if not args:
        print(f"필수 값이 없습니다: {name}")
        return None

    return parse_int_text(args[0], name)


#  문자열을 정수로 변환하고 최소값 조건까지 검사하는 공통 함수
def parse_int_text(
    raw: str,
    name: str,
    *,
    min_value: int | None = None,
) -> int | None:
    if raw == "":
        print(f"필수 값이 없습니다: {name}")
        return None

    try:
        value = int(raw)
    except ValueError:
        print(f"잘못된 값: {name}")
        return None

    if min_value is not None and value < min_value:
        print(f"잘못된 값: {name}")
        return None

    return value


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