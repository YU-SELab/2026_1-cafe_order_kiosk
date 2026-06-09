from __future__ import annotations

import shlex
from dataclasses import dataclass
from datetime import timedelta

from cafe_order_kiosk.models import OrderStatus
from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.utils import format_money


@dataclass
class CLIState:
    current_order_id: int | None = None


def run_cli() -> int:
    store = KioskStore.with_default_menu()
    state = CLIState()

    print_welcome_screen()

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
    print("\t도움말")
    print("\t종료")

# 시작 화면 출력 함수
def print_welcome_screen() -> None:
    print("\n" + "=" * 45)
    print("      ☕ 카페 주문 키오스크에 오신 것을 환영합니다 ☕      ")
    print("=" * 45)
    print("[ 주요 명령어 안내 ]")
    print(" * 메뉴        : 전체 메뉴판 및 옵션 보기")
    print(" * 주문 생성   : 새로운 주문 시작하기")
    print(" * 주문 추가   : 메뉴 담기 (예: 주문 추가 1 1 => 아메리카노 한 잔 추가")
    print(" * 결제        : 완료 및 결제하기 (예: 결제 카드)")
    print(" * 도움말      : 모든 명령어 확인")
    print(" * 종료        : 키오스크 종료")
    print("=" * 45)
    print("※ 가격은 원 단위입니다.\n")

def handle_menu(store: KioskStore) -> None:
    print("메뉴:")
    for item in store.list_menu():
        description = f" - {item.description}" if item.description else ""
        print(
            f"\t{item.id}. {item.name} ({item.category}) - {format_money(item.price)}"
            f"{description}"
        )

    print("\n[추가 가능 옵션 (Coffee 메뉴 한정)]")
    for opt in store.list_options():
        price_str = f" - {format_money(opt.price)}"
        print(f"\t{opt.id}. {opt.name} {price_str}")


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
            print("사용법: 주문 추가 <메뉴_id> <수량>")
            return
        elif len(tail) >= 3:
            print("사용법: 주문 추가 <메뉴_id> <수량>")
            return
        menu_id = parse_int_arg(tail[:1], "menu_id")
        quantity = parse_int_arg(tail[1:2], "qty")
        if menu_id is None or quantity is None:
            return

        menu_item = store.get_menu_item(menu_id)
        if menu_item is None:
            print("해당 메뉴를 찾을 수 없습니다.")
            return

        options = []
        if menu_item.category == "coffee":
            while True:
                choice = input(f"\n☕ '{menu_item.name}'에 옵션을 추가하시겠습니까? (예/아니오): ").strip().lower()
                if choice in ['예', '네', 'y', 'yes']:
                    print("\n[추가 가능 옵션]")
                    options_list = store.list_options()
                    for opt in options_list:
                        price_str = f"+{format_money(opt.price)}원" if opt.price > 0 else "무료"
                        print(f"  {opt.id}. {opt.name} ({price_str})")

                    opt_input = input("\n추가할 옵션의 번호를 띄어쓰기로 구분하여 입력하세요 (예: 1 3): ").strip()
                    if opt_input:
                        selected_ids = opt_input.split()
                        option_map = {str(opt.id): opt.name for opt in options_list}

                        valid = True
                        for oid in selected_ids:
                            if oid in option_map:
                                options.append(option_map[oid])
                            else:
                                print(f"잘못된 옵션 번호입니다: '{oid}'")
                                valid = False
                                break

                        if not valid:
                            options = []
                            continue
                    break
                elif choice in ['아니오', '아니요', 'n', 'no']:
                    break
                else:
                    print("잘못된 입력입니다. '예' 또는 '아니오'를 입력해 주세요.")

        try:
            store.add_item(state.current_order_id, menu_id, quantity, options)
        except ValueError as exc:
            print(str(exc))
            return
        print("항목이 추가되었습니다.")
        # (삭제, 조회, 취소 부분은 기존 코드와 동일)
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

    # --- 영수증 출력 선택 ---
    while True:
        choice = input("영수증을 출력하시겠습니까? (예/아니오): ").strip().lower()
        if choice in ['예','네','y', 'yes']:
            print_receipt(order, method, amount)
            break
        elif choice in ['아니오','아니요','n', 'no']:
            print("결제가 마무리되었습니다.")
            break
        else:
            print("잘못된 입력입니다. 예 또는 아니오를 입력해 주세요.")


def print_order(order) -> None:
    print(f"주문 #{order.id} ({format_status(order.status)})")
    if order.note:
        print(f"메모: {order.note}")
    if not order.items:
        print("  (비어 있음)")
        return

    for idx, item in enumerate(order.items, start=1):
        options = f" [{', '.join(opt.name for opt in item.options)}]" if item.options else ""
        print(
            f"  {idx}. {item.name}{options} x{item.quantity}"
            f" - {format_money(item.line_total)}"
        )
    print(f"합계: {format_money(order.total)}")


def print_receipt(order, method: str, amount: int) -> None:
    print("\n" + "=" * 40)
    print("             영 수 증             ")
    print("=" * 40)

    print(f"주문 번호 : {order.id}")

    if order.paid_at:
        kst_time = order.paid_at + timedelta(hours=9)
        time_str = kst_time.strftime('%Y-%m-%d %H:%M:%S')
    else:
        time_str = '알 수 없음'
    print(f"결제 일시 : {time_str}")
    print("-" * 40)

    print(f"{'메뉴명':<15} {'수량':>5} {'금액':>10}")
    print("-" * 40)
    for item in order.items:
        options_str = f" (+{', '.join(opt.name for opt in item.options)})" if item.options else ""
        name_disp = f"{item.name}{options_str}"
        print(f"{name_disp:<15} {item.quantity:>5} {format_money(item.line_total):>10}")

    print("-" * 40)

    total = order.total
    vat = int(total * 0.1)
    supply = total - vat

    print(f"{'공급가액':<20} {format_money(supply):>15}")
    print(f"{'부가세':<20} {format_money(vat):>15}")
    print("-" * 40)
    print(f"{'총 결제금액':<20} {format_money(total):>15}")
    print(f"{'결제 수단':<20} {method:>15}")
    print(f"{'받은 금액':<20} {format_money(amount):>15}")

    if amount > total:
        print(f"{'거스름돈':<20} {format_money(amount - total):>15}")

    print("=" * 40)
    print("        이용해 주셔서 감사합니다        ")
    print("=" * 40 + "\n")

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
