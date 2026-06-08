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
        elif command in {"재고", "stock"}:              # ★ 재고 명령어 추가
            handle_stock(store, args)
        elif command in {"품절목록", "soldout"}:        # ★ 품절 목록 명령어 추가
            handle_sold_out(store)
        else:
            print("알 수 없는 명령입니다. '도움말'을 입력하세요.")
 
    print("종료합니다.")
    return 0
 
 
# ------------------------------------------------------------------ #
#  도움말
# ------------------------------------------------------------------ #
 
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
    print("\t재고 조회 <메뉴_id>        - 특정 메뉴 재고 확인")
    print("\t재고 보충 <메뉴_id> <수량> - 재고 추가 (관리자)")
    print("\t재고 설정 <메뉴_id> <수량> - 재고 직접 지정 (관리자)")
    print("\t품절목록                   - 품절 메뉴 전체 조회")
    print("\t도움말")
    print("\t종료")
 
 
# ------------------------------------------------------------------ #
#  메뉴 출력 — 품절 표시 추가
# ------------------------------------------------------------------ #
 
def handle_menu(store: KioskStore) -> None:
    print("메뉴:")
    for item in store.list_menu(only_available=True):
        description = f" - {item.description}" if item.description else ""
 
        # ★ 품절 여부에 따라 표시 분기
        if item.is_sold_out:
            stock_label = " [품절]"
        else:
            stock_label = f" (재고: {item.stock}개)"
 
        print(
            f"\t{item.id}. {item.name} ({item.category})"
            f" - {format_money(item.price)}"
            f"{stock_label}"
            f"{description}"
        )
 
 
# ------------------------------------------------------------------ #
#  주문 처리
# ------------------------------------------------------------------ #
 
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
            [opt.strip() for opt in options_text.split(",") if opt.strip()]
            if options_text
            else []
        )
        try:
            store.add_item(state.current_order_id, menu_id, quantity, options)
        except ValueError as exc:
            print(str(exc))
            return
 
        # ★ 추가 성공 후 남은 재고 안내
        menu_item = store.get_menu_item(menu_id)
        if menu_item is not None:
            remaining = menu_item.stock
            if remaining == 0:
                print(f"항목이 추가되었습니다. ('{menu_item.name}' 재고 소진 — 품절)")
            else:
                print(f"항목이 추가되었습니다. ('{menu_item.name}' 남은 재고: {remaining}개)")
        else:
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
        print("항목이 삭제되었습니다. (재고가 복원되었습니다)")  # ★ 복원 안내
 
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
        print(f"주문 #{order.id}가 취소되었습니다. (재고가 복원되었습니다)")  # ★ 복원 안내
 
    else:
        print("알 수 없는 주문 명령어입니다.")
 
 
# ------------------------------------------------------------------ #
#  주문 목록
# ------------------------------------------------------------------ #
 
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
 
 
# ------------------------------------------------------------------ #
#  결제
# ------------------------------------------------------------------ #
 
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
 
    print(f"주문 #{order.id} 결제 완료 ({method}) — {format_money(amount)}")
 
 
# ------------------------------------------------------------------ #
#  ★ 재고 관리 (신규)
# ------------------------------------------------------------------ #
 
def handle_stock(store: KioskStore, args: list[str]) -> None:
    """
    재고 조회 / 보충 / 직접 설정을 처리합니다.
 
    사용법:
        재고 조회 <메뉴_id>
        재고 보충 <메뉴_id> <수량>
        재고 설정 <메뉴_id> <수량>
    """
    if not args:
        print("재고 명령어: 조회, 보충, 설정")
        print("  재고 조회 <메뉴_id>")
        print("  재고 보충 <메뉴_id> <수량>")
        print("  재고 설정 <메뉴_id> <수량>")
        return
 
    action, tail = args[0], args[1:]
 
    if action in {"조회", "check"}:
        menu_id = parse_int_arg(tail, "menu_id")
        if menu_id is None:
            return
        item = store.get_menu_item(menu_id)
        if item is None:
            print("메뉴 아이템을 찾을 수 없습니다.")
            return
        status = "[품절]" if item.is_sold_out else f"재고 {item.stock}개"
        print(f"{item.name} ({item.category}) — {status}")
 
    elif action in {"보충", "restock"}:
        if len(tail) < 2:
            print("사용법: 재고 보충 <메뉴_id> <수량>")
            return
        menu_id = parse_int_arg(tail[:1], "menu_id")
        quantity = parse_int_arg(tail[1:2], "수량")
        if menu_id is None or quantity is None:
            return
        try:
            item = store.restock(menu_id, quantity)
        except ValueError as exc:
            print(str(exc))
            return
        print(f"'{item.name}' 재고 보충 완료 — 현재 재고: {item.stock}개")
 
    elif action in {"설정", "set"}:
        if len(tail) < 2:
            print("사용법: 재고 설정 <메뉴_id> <수량>")
            return
        menu_id = parse_int_arg(tail[:1], "menu_id")
        stock = parse_int_arg(tail[1:2], "수량")
        if menu_id is None or stock is None:
            return
        try:
            item = store.set_stock(menu_id, stock)
        except ValueError as exc:
            print(str(exc))
            return
        status = "[품절]" if item.is_sold_out else f"현재 재고: {item.stock}개"
        print(f"'{item.name}' 재고 설정 완료 — {status}")
 
    else:
        print("알 수 없는 재고 명령어입니다. (조회 / 보충 / 설정)")
 
 
# ------------------------------------------------------------------ #
#  ★ 품절 목록 (신규)
# ------------------------------------------------------------------ #
 
def handle_sold_out(store: KioskStore) -> None:
    """품절된 메뉴 아이템 전체를 출력합니다."""
    sold_out_items = store.list_sold_out()
    if not sold_out_items:
        print("현재 품절된 메뉴가 없습니다.")
        return
 
    print(f"품절 메뉴 ({len(sold_out_items)}개):")
    for item in sold_out_items:
        print(f"\t{item.id}. {item.name} ({item.category}) — {format_money(item.price)}")
 
 
# ------------------------------------------------------------------ #
#  주문 출력
# ------------------------------------------------------------------ #
 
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
 
 
# ------------------------------------------------------------------ #
#  유틸리티
# ------------------------------------------------------------------ #
 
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
        "open":      OrderStatus.OPEN,
        "paid":      OrderStatus.PAID,
        "canceled":  OrderStatus.CANCELED,
        "진행중":    OrderStatus.OPEN,
        "결제완료":  OrderStatus.PAID,
        "취소":      OrderStatus.CANCELED,
    }
    status = status_map.get(normalized)
    if status is None:
        print("잘못된 상태입니다. 진행중, 결제완료, 취소 중에서 선택하세요.")
    return status
 
 
def format_status(status: OrderStatus) -> str:
    status_map = {
        OrderStatus.OPEN:     "진행중",
        OrderStatus.PAID:     "결제완료",
        OrderStatus.CANCELED: "취소",
    }
    return status_map.get(status, status.value)
