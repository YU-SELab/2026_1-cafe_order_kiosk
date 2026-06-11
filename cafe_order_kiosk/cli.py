from __future__ import annotations

import shlex
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from cafe_order_kiosk.models import Order, OrderStatus
from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.utils import format_money


ORDER_SAVE_DIR = Path("saved_orders")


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
        command, args = normalize_command(tokens)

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
        elif command in {"저장목록", "saved-orders"}:
            handle_saved_orders()
        elif command in {"주문확인", "show-saved"}:
            handle_saved_order_detail(args)
        elif command in {"결제", "pay"}:
            handle_pay(store, state, args)
        else:
            print("알 수 없는 명령입니다. '도움말'을 입력하세요.")

    print("종료합니다.")
    return 0


def normalize_command(tokens: list[str]) -> tuple[str, list[str]]:
    command = tokens[0]
    args = tokens[1:]

    order_actions = {
        "생성",
        "선택",
        "추가",
        "삭제",
        "조회",
        "저장",
        "취소",
        "확인",
        "new",
        "select",
        "add",
        "remove",
        "show",
        "save",
        "cancel",
    }

    for action in order_actions:
        if command == f"주문{action}":
            return "주문", [action, *args]

    if command == "주문" and args and args[0] == "목록":
        return "주문목록", ["목록", *args[1:]]

    if command == "저장" and args and args[0] == "목록":
        return "저장목록", args[1:]

    return command, args


def print_help() -> None:
    print("명령어:")
    print("\t메뉴")
    print("\t주문 생성 [메모] 또는 주문생성 [메모]")
    print("\t주문 선택 <주문_id> 또는 주문선택 <주문_id>")
    print("\t주문 추가 <메뉴_id> <수량> [옵션] 또는 주문추가 <메뉴_id> <수량> [옵션]")
    print("\t주문 삭제 <라인번호> 또는 주문삭제 <라인번호>")
    print("\t주문 조회 또는 주문조회")
    print("\t주문 저장 또는 주문저장")
    print("\t주문 취소 또는 주문취소")
    print("\t주문목록 목록 [진행중|결제완료|취소]")
    print("\t저장목록 또는 저장 목록")
    print("\t주문확인 <파일명> 또는 주문 확인 <파일명>")
    print("\t결제 <방법> [금액]")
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
        print("주문 명령어: 생성, 선택, 추가, 삭제, 조회, 저장, 취소")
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
        order = get_current_order(store, state)
        if order is None:
            return
        print_order(order)

    elif action in {"저장", "save"}:
        order = get_current_order(store, state)
        if order is None:
            return
        saved_path = save_order_to_file(order)
        print(f"주문 내역이 저장되었습니다: {saved_path}")

    elif action in {"확인"}:
        handle_saved_order_detail(tail)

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


def handle_saved_orders() -> None:
    files = list_saved_order_files()
    if not files:
        print("저장된 주문 내역 파일이 없습니다.")
        return

    print("저장된 주문 내역:")
    for file_path in files:
        print(f"\t{file_path.name}")


def handle_saved_order_detail(args: list[str]) -> None:
    if not args:
        print("사용법: 주문확인 <파일명>")
        return

    filename = Path(args[0]).name
    file_path = ORDER_SAVE_DIR / filename

    if not file_path.exists() or not file_path.is_file():
        print("저장된 주문 파일을 찾을 수 없습니다. '저장목록'을 확인하세요.")
        return

    print(file_path.read_text(encoding="utf-8"))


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


def get_current_order(store: KioskStore, state: CLIState) -> Order | None:
    if state.current_order_id is None:
        print("선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.")
        return None

    order = store.get_order(state.current_order_id)
    if order is None:
        print("주문을 찾을 수 없습니다.")
        return None

    return order


def save_order_to_file(order: Order) -> Path:
    ORDER_SAVE_DIR.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    file_path = ORDER_SAVE_DIR / f"order_{order.id}_{timestamp}.txt"
    file_path.write_text(build_order_text(order), encoding="utf-8")

    return file_path


def list_saved_order_files() -> list[Path]:
    if not ORDER_SAVE_DIR.exists():
        return []

    return sorted(
        file_path
        for file_path in ORDER_SAVE_DIR.iterdir()
        if file_path.is_file() and file_path.suffix == ".txt"
    )


def build_order_text(order: Order) -> str:
    lines = [
        "카페 주문 내역",
        "=" * 24,
        f"주문 번호: #{order.id}",
        f"상태: {format_status(order.status)}",
        f"생성 시각: {format_datetime(order.created_at)}",
    ]

    if order.paid_at:
        lines.append(f"결제 시각: {format_datetime(order.paid_at)}")

    if order.canceled_at:
        lines.append(f"취소 시각: {format_datetime(order.canceled_at)}")

    if order.note:
        lines.append(f"메모: {order.note}")

    lines.append("")
    lines.append("주문 항목")

    if not order.items:
        lines.append("- 비어 있음")
    else:
        for idx, item in enumerate(order.items, start=1):
            options = f" [{', '.join(item.options)}]" if item.options else ""
            lines.append(
                f"{idx}. {item.name}{options} x{item.quantity} "
                f"- {format_money(item.line_total)}"
            )

    lines.append("")
    lines.append(f"합계: {format_money(order.total)}")

    if order.payment:
        lines.append("")
        lines.append("결제 정보")
        lines.append(f"결제 방법: {order.payment.method}")
        lines.append(f"결제 금액: {format_money(order.payment.amount)}")
        lines.append(f"결제 시간: {format_datetime(order.payment.paid_at)}")

    return "\n".join(lines)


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


def format_datetime(value) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")


def format_status(status: OrderStatus) -> str:
    status_map = {
        OrderStatus.OPEN: "진행중",
        OrderStatus.PAID: "결제완료",
        OrderStatus.CANCELED: "취소",
    }

    return status_map.get(status, status.value)