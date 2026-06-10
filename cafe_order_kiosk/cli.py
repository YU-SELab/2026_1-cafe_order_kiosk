from dataclasses import dataclass

from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.models import Order, OrderStatus


@dataclass
class CLIState:
    current_order_id: int | None = None


def run_cli() -> None:
    store = KioskStore.with_default_menu()
    state = CLIState()

    print("카페 주문 키오스크입니다.")
    print("'도움말'을 입력하면 사용 가능한 명령어를 볼 수 있습니다.")

    while True:
        raw_command = input("> ").strip()

        if not raw_command:
            continue

        parts = raw_command.split()
        command = parts[0]
        args = parts[1:]

        if command in {"종료", "exit", "quit"}:
            print("키오스크를 종료합니다.")
            break
        elif command in {"도움말", "help"}:
            print_help()
        elif command in {"메뉴", "menu"}:
            handle_menu(store)
        elif command in {"주문", "order"}:
            handle_order(store, state, args)
        elif command in {"결제", "pay"}:
            handle_pay(store, state, args)
        else:
            print("알 수 없는 명령입니다. '도움말'을 입력하세요.")


def print_help() -> None:
    print("사용 가능한 명령어")
    print("\t메뉴")
    print("\t주문 생성 [메모]")
    print("\t주문 추가 <메뉴ID> [수량] [옵션...]")
    print("\t주문 삭제 <항목번호>")
    print("\t주문 조회")
    print("\t주문 목록")
    print("\t주문 선택 <주문ID>")
    print("\t주문 취소")
    print("\t결제 <방법> [금액]")
    print("\t도움말")
    print("\t종료")


def handle_menu(store: KioskStore) -> None:
    menu_items = store.list_menu()

    if not menu_items:
        print("등록된 메뉴가 없습니다.")
        return

    print("메뉴 목록")
    for item in menu_items:
        description = f" - {item.description}" if item.description else ""
        print(
            f"{item.id}. {item.name} "
            f"({format_money(item.price)}원){description}"
        )


def handle_order(store: KioskStore, state: CLIState, args: list[str]) -> None:
    if not args:
        print("사용법: 주문 <생성|추가|삭제|조회|목록|선택|취소> ...")
        return

    action = args[0]
    tail = args[1:]

    if action in {"생성", "create"}:
        note = " ".join(tail) if tail else ""
        order = store.create_order(note=note)
        state.current_order_id = order.id
        print(f"주문 #{order.id} 생성 완료")
        return

    if action in {"목록", "list"}:
        handle_order_list(store, state)
        return

    if action in {"선택", "select"}:
        handle_select_order(store, state, tail)
        return

    if state.current_order_id is None:
        print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
        return

    if action in {"추가", "add"}:
        handle_add_item(store, state, tail)
    elif action in {"삭제", "remove", "delete"}:
        handle_remove_item(store, state, tail)
    elif action in {"조회", "show"}:
        order = store.get_order(state.current_order_id)
        if order is None:
            print("주문을 찾을 수 없습니다.")
            return
        print_order(order)
    elif action in {"취소", "cancel"}:
        handle_cancel_order(store, state)
    else:
        print("알 수 없는 주문 명령입니다.")


def handle_add_item(store: KioskStore, state: CLIState, args: list[str]) -> None:
    if not args:
        print("사용법: 주문 추가 <메뉴ID> [수량] [옵션...]")
        return

    try:
        menu_item_id = int(args[0])
    except ValueError:
        print("메뉴ID는 숫자로 입력하세요.")
        return

    quantity = 1
    options_start_index = 1

    if len(args) >= 2:
        try:
            quantity = int(args[1])
            options_start_index = 2
        except ValueError:
            quantity = 1
            options_start_index = 1

    options = args[options_start_index:]

    try:
        order = store.add_item(
            state.current_order_id,
            menu_item_id=menu_item_id,
            quantity=quantity,
            options=options,
        )
    except ValueError as exc:
        print(str(exc))
        return

    print(f"주문 #{order.id}에 메뉴가 추가되었습니다.")
    print_order(order)


def handle_remove_item(store: KioskStore, state: CLIState, args: list[str]) -> None:
    if not args:
        print("사용법: 주문 삭제 <항목번호>")
        return

    try:
        item_index = int(args[0])
    except ValueError:
        print("항목번호는 숫자로 입력하세요.")
        return

    try:
        order = store.remove_item(state.current_order_id, line_index=item_index)
    except ValueError as exc:
        print(str(exc))
        return

    print(f"주문 #{order.id}에서 항목이 삭제되었습니다.")
    print_order(order)


def handle_order_list(store: KioskStore, state: CLIState) -> None:
    orders = store.list_orders()

    if not orders:
        print("등록된 주문이 없습니다.")
        return

    print("주문 목록")
    for order in orders:
        marker = " *" if order.id == state.current_order_id else ""
        print(f"{build_order_summary_line(order)}{marker}")


def handle_select_order(store: KioskStore, state: CLIState, args: list[str]) -> None:
    if not args:
        print("사용법: 주문 선택 <주문ID>")
        return

    try:
        order_id = int(args[0])
    except ValueError:
        print("주문ID는 숫자로 입력하세요.")
        return

    order = store.get_order(order_id)

    if order is None:
        print("주문을 찾을 수 없습니다.")
        return

    state.current_order_id = order.id
    print(f"주문 #{order.id} 선택 완료")
    print_order(order)


def handle_cancel_order(store: KioskStore, state: CLIState) -> None:
    if state.current_order_id is None:
        print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
        return

    try:
        order = store.cancel_order(state.current_order_id)
    except ValueError as exc:
        print(str(exc))
        return

    print(f"주문 #{order.id} 취소 완료")
    print_order(order)


def handle_pay(store: KioskStore, state: CLIState, args: list[str]) -> None:
    if state.current_order_id is None:
        print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
        return

    if not args:
        print("사용법: 결제 <방법> [금액]")
        return

    method = args[0]
    order = store.get_order(state.current_order_id)

    if order is None:
        print("주문을 찾을 수 없습니다.")
        return

    if len(args) >= 2:
        try:
            amount = int(args[1])
        except ValueError:
            print("금액은 숫자로 입력하세요.")
            return
    else:
        amount = order.total

    try:
        paid_order = store.pay_order(order.id, method=method, amount=amount)
    except ValueError as exc:
        print(str(exc))
        return

    print(f"주문 #{paid_order.id} 결제 완료 ({method}).")


def build_order_summary_line(order: Order) -> str:
    return (
        f"#{order.id} | "
        f"상태: {format_status(order.status)} | "
        f"항목 수: {len(order.items)} | "
        f"합계: {format_money(order.total)}원"
    )


def print_order(order: Order) -> None:
    print(f"주문 #{order.id}")
    print(f"상태: {format_status(order.status)}")

    if order.note:
        print(f"메모: {order.note}")

    if not order.items:
        print("주문 항목이 없습니다.")
    else:
        for index, item in enumerate(order.items, start=1):
            options = f" [{', '.join(item.options)}]" if item.options else ""
            print(
                f"{index}. {item.name}{options} x{item.quantity} "
                f"- {format_money(item.line_total)}원"
            )

    print(f"합계: {format_money(order.total)}원")


def format_status(status: OrderStatus) -> str:
    if status is OrderStatus.OPEN:
        return "열림"
    if status is OrderStatus.PAID:
        return "결제 완료"
    if status is OrderStatus.CANCELED:
        return "취소됨"

    return str(status)


def format_money(amount: int) -> str:
    return f"{amount:,}"


if __name__ == "__main__":
    run_cli()