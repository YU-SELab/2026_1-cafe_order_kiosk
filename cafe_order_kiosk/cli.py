from __future__ import annotations

import shlex
from dataclasses import dataclass

from models import OrderStatus, Order
from kiosk_store import KioskStore
from utils import format_money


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
        else:
            print("알 수 없는 명령입니다. '도움말'을 입력하세요.")

    return 0


def print_help() -> None:
    print("명령어 목록:")
    print("  도움말, help")
    print("  메뉴, menu")
    print("  주문, order")
    print("  주문목록, orders")
    print("  결제, pay")
    print("  종료, 끝, quit, exit")


def handle_menu(store: KioskStore) -> None:
    items = store.get_menu()
    if not items:
        print("등록된 메뉴가 없습니다.")
        return

    print("--- 메뉴 목록 ---")
    for item in items:
        status = "" if item.is_available else " (품절)"
        desc = f" - {item.description}" if item.description else ""
        print(f"[{item.id}] {item.name} ({item.category}): {format_money(item.price)}원{status}{desc}")


def handle_order(store: KioskStore, state: CLIState, args: list[str]) -> None:
    if not args:
        print("사용법: 주문 [생성|조회|추가|삭제|취소] [인자...]")
        return

    sub = args[0]
    sub_args = args[1:]

    if sub == "생성":
        order = store.create_order()
        state.current_order_id = order.id
        print(f"새 주문이 생성되었습니다. 주문 번호: #{order.id}")
        if order.note:
            print(f"메모: {order.note}")
    elif sub == "조회":
        order_id = parse_int_arg(sub_args, "주문번호") if sub_args else state.current_order_id
        if order_id is None:
            print("조회할 주문 번호를 지정하거나 먼저 주문을 생성하세요.")
            return
        try:
            order = store.get_order(order_id)
            print_order(order)
        except ValueError as e:
            print(f"오류: {e}")
    elif sub == "추가":
        if state.current_order_id is None:
            print("먼저 주문을 생성하세요.")
            return
        if len(sub_args) < 2:
            print("사용법: 주문 추가 [메뉴ID] [수량] [옵션1,옵션2...]")
            return
        menu_id = parse_int_arg(sub_args[0:1], "메뉴ID")
        qty = parse_int_arg(sub_args[1:2], "수량")
        if menu_id is None or qty is None:
            return
        options = sub_args[2].split(",") if len(sub_args) > 2 else []
        try:
            store.add_item(state.current_order_id, menu_id, qty, options)
            print(f"주문 #{state.current_order_id}번에 상품이 추가되었습니다.")
        except ValueError as e:
            print(f"오류: {e}")
    elif sub == "삭제":
        if state.current_order_id is None:
            print("현재 선택된 주문이 없습니다.")
            return
        line_idx = parse_int_arg(sub_args, "상품번호")
        if line_idx is None:
            return
        try:
            store.remove_item(state.current_order_id, line_idx)
            print(f"주문 #{state.current_order_id}번에서 {line_idx}번 상품이 삭제되었습니다.")
        except ValueError as e:
            print(f"오류: {e}")
    elif sub == "취소":
        order_id = parse_int_arg(sub_args, "주문번호") if sub_args else state.current_order_id
        if order_id is None:
            return
        try:
            store.cancel_order(order_id)
            print(f"주문 #{order_id}번이 취소되었습니다.")
            if state.current_order_id == order_id:
                state.current_order_id = None
        except ValueError as e:
            print(f"오류: {e}")
    else:
        print(f"알 수 없는 주문 서브 명령: {sub}")


def handle_orders(store: KioskStore, args: list[str]) -> None:
    status = None
    if args:
        status = parse_status(args[0])
        if status is None:
            return

    orders = store.list_orders(status)
    if not orders:
        print("주문 내역이 없습니다.")
        return

    print(f"--- 주문 목록 ({args[0] if args else '전체'}) ---")
    for order in orders:
        print(f"#{order.id} [{format_status(order.status)}] 상품 수: {len(order.items)}개, 총액: {format_money(order.total)}원")


def handle_pay(store: KioskStore, state: CLIState, args: list[str]) -> None:
    order_id = state.current_order_id
    if not order_id:
        print("결제 진행할 현재 주문이 존재하지 않습니다.")
        return

    try:
        order = store.get_order(order_id)
    except ValueError as e:
        print(f"오류: {e}")
        return

    if len(args) < 1:
        print("사용법: 결제 [카드|현금|수단명]")
        return

    method = args[0]
    amount = order.total

    try:
        updated_order = store.pay_order(order_id, method, amount)
        print(f"주문 #{order_id} 결제 완료 ({method}).")
        
        # Prints receipt layout right after successful payment validation
        print_receipt(updated_order)
        
        state.current_order_id = None
    except ValueError as e:
        print(f"오류: {e}")


# Fixed Type Hint: Explicitly set order parameter to expect Order data structure
def print_order(order: Order) -> None:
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


# Fixed Type Hint: Explicitly set order parameter to expect Order data structure
def print_receipt(order: Order) -> None:
    if not order.payment:
        return

    width = 42
    print("\n" + "=" * width)
    print("☕ 영 수 증 (RECEIPT) ☕".center(width - 6))
    print("=" * width)
    
    time_str = order.payment.paid_at.strftime("%Y-%m-%d %H:%M:%S")
    print(f" 주문 번호 : #{order.id}")
    print(f" 결제 일시 : {time_str}")
    print(f" 결제 수단 : {order.payment.method}")
    print("-" * width)
    
    print(f" {'메뉴명':<16}{'수량':<6}{'금액':>14}")
    print("-" * width)
    
    for item in order.items:
        options_str = f"({','.join(item.options)})" if item.options else ""
        display_name = f"{item.name}{options_str}"
        
        if len(display_name) > 15:
            display_name = display_name[:13] + ".."
            
        print(f"  {display_name:<15}{item.quantity:<6}{format_money(item.line_total):>12}원")
        
    print("-" * width)
    
    total_val = order.payment.amount
    supply_value = int(total_val / 1.1)
    vat_value = total_val - supply_value
    
    print(f"  공급가액 : {format_money(supply_value):>26}원")
    print(f"  부 가 세 (10%) : {format_money(vat_value):>20}원")
    print("=" * width)
    print(f" 💰 총 결제 금액 : {format_money(total_val):>21}원")
    print("=" * width)
    print("이용해 주셔서 감사합니다!".center(width - 4))
    print("=" * width + "\n")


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
    res = status_map.get(normalized)
    if res is None:
        print(f"올바르지 않은 상태 상태입니다: {raw} (가능한 값: 진행중, 결제완료, 취소)")
    return res


def format_status(status: OrderStatus) -> str:
    status_map = {
        OrderStatus.OPEN: "진행중",
        OrderStatus.PAID: "결제완료",
        OrderStatus.CANCELED: "취소됨",
    }
    return status_map.get(status, str(status))