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
        elif command in {"영수증", "receipt"}:
            handle_receipt(store, state)
        else:
            print("알 수 없는 명령입니다. '도움말'을 입력하세요.")


def print_help() -> None:
    print("사용 가능한 명령어")
    print("\t메뉴")
    print("\t주문 생성 [메모]")
    print("\t주문 추가 <메뉴ID> [수량] [옵션...]")
    print("\t주문 삭제 <항목번호>")
    print("\t주문 쿠폰 <쿠폰코드>")
    print("\t주문 조회")
    print("\t결제 <방법> [금액]")
    print("\t영수증")
    print("\t도움말")
    print("\t종료")


def handle_menu(store: KioskStore) -> None:
    menu_items = get_menu_items(store)

    if not menu_items:
        print("등록된 메뉴가 없습니다.")
        return

    print("메뉴 목록")
    for item in menu_items:
        description = f" - {item.description}" if getattr(item, "description", "") else ""
        print(
            f"{item.id}. {item.name} "
            f"({format_money(item.price)}원){description}"
        )


def get_menu_items(store: KioskStore) -> list:
    if hasattr(store, "list_menu"):
        return list(store.list_menu())

    if hasattr(store, "menu_items"):
        return list(store.menu_items)

    if hasattr(store, "menu"):
        menu = store.menu
        if isinstance(menu, dict):
            return list(menu.values())
        return list(menu)

    return []


def handle_order(store: KioskStore, state: CLIState, args: list[str]) -> None:
    if not args:
        print("사용법: 주문 <생성|추가|삭제|쿠폰|조회> ...")
        return

    action = args[0]
    tail = args[1:]

    if action in {"생성", "create"}:
        note = " ".join(tail) if tail else ""
        order = store.create_order(note=note)
        state.current_order_id = order.id
        print(f"주문 #{order.id} 생성 완료")
        return

    if state.current_order_id is None:
        print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
        return

    if action in {"추가", "add"}:
        handle_add_item(store, state, tail)
    elif action in {"삭제", "remove", "delete"}:
        handle_remove_item(store, state, tail)
    elif action in {"쿠폰", "coupon"}:
        handle_apply_coupon(store, state, tail)
    elif action in {"조회", "show"}:
        order = store.get_order(state.current_order_id)
        if order is None:
            print("주문을 찾을 수 없습니다.")
            return
        print_order(order)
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
        order = store.remove_item(state.current_order_id, item_index)
    except ValueError as exc:
        print(str(exc))
        return

    print(f"주문 #{order.id}에서 항목이 삭제되었습니다.")
    print_order(order)


def handle_apply_coupon(store: KioskStore, state: CLIState, args: list[str]) -> None:
    if state.current_order_id is None:
        print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
        return

    if not args:
        print("사용법: 주문 쿠폰 <쿠폰코드>")
        return

    try:
        order = store.apply_coupon(state.current_order_id, args[0])
    except ValueError as exc:
        print(str(exc))
        return

    print(
        f"{order.coupon_code} 쿠폰이 적용되었습니다. "
        f"할인율: {order.discount_rate}%"
    )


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


def handle_receipt(store: KioskStore, state: CLIState) -> None:
    if state.current_order_id is None:
        print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
        return

    order = store.get_order(state.current_order_id)

    if order is None:
        print("주문을 찾을 수 없습니다.")
        return

    print(build_receipt_text(order))


def build_receipt_text(order: Order) -> str:
    lines = [
        "=" * 32,
        f"카페 주문 영수증 - 주문 #{order.id}",
        "-" * 32,
        f"상태: {format_status(order.status)}",
    ]

    if order.note:
        lines.append(f"메모: {order.note}")

    if not order.items:
        lines.append("주문 항목이 없습니다.")
    else:
        for index, item in enumerate(order.items, start=1):
            options = f" [{', '.join(item.options)}]" if item.options else ""
            lines.append(
                f"{index}. {item.name}{options} x{item.quantity} "
                f"- {format_money(item.line_total)}원"
            )

    lines.append("-" * 32)

    if order.discount_amount > 0:
        lines.append(f"소계: {format_money(order.subtotal)}원")
        lines.append(
            f"할인: -{format_money(order.discount_amount)}원 "
            f"({order.coupon_code}, {order.discount_rate}%)"
        )

    lines.append(f"합계: {format_money(order.total)}원")

    if order.payment is not None:
        lines.append(f"결제수단: {order.payment.method}")
        lines.append(f"결제금액: {format_money(order.payment.amount)}원")

    lines.append("=" * 32)

    return "\n".join(lines)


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

    if order.discount_amount > 0:
        print(f"소계: {format_money(order.subtotal)}원")
        print(
            f"할인: -{format_money(order.discount_amount)}원 "
            f"({order.coupon_code}, {order.discount_rate}%)"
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