from __future__ import annotations

import shlex
from dataclasses import dataclass
from typing import Any

from cafe_order_kiosk.models import OrderStatus, Order
from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.utils import format_money


@dataclass
class CLIState:
    current_order_id: int | None = None
    language: str = "ko"


MESSAGES = {
    "title": {"ko": "카페 주문 키오스크", "en": "Cafe Order Kiosk"},
    "welcome": {
        "ko": "명령어 목록은 '도움말'을 입력하세요. 가격은 원 단위 정수입니다.",
        "en": "Type 'help' for commands. Prices are in KRW."
    },
    "exit": {"ko": "종료합니다.", "en": "Exiting."},
    "unknown_command": {
        "ko": "알 수 없는 명령입니다. '도움말'을 입력하세요.",
        "en": "Unknown command. Type 'help'."
    },
    "help_title": {"ko": "명령어:", "en": "Commands:"},
    "help_menu": {"ko": "\t메뉴 (menu)", "en": "\tmenu"},
    "help_order_new": {"ko": "\t주문 생성 [메모] (order new)", "en": "\torder new [note]"},
    "help_order_select": {"ko": "\t주문 선택 <주문_id> (order select)", "en": "\torder select <order_id>"},
    "help_order_add": {"ko": "\t주문 추가 <메뉴_id> <수량> [옵션] (order add)", "en": "\torder add <menu_id> <qty> [options]"},
    "help_order_remove": {"ko": "\t주문 삭제 <라인번호> (order remove)", "en": "\torder remove <line_index>"},
    "help_order_show": {"ko": "\t주문 조회 (order show)", "en": "\torder show"},
    "help_order_cancel": {"ko": "\t주문 취소 (order cancel)", "en": "\torder cancel"},
    "help_orders_list": {"ko": "\t주문목록 목록 [진행중|결제완료|취소] (orders list)", "en": "\torders list [open|paid|canceled]"},
    "help_pay": {"ko": "\t결제 <방법> [금액] (pay)", "en": "\tpay <method> [amount]"},
    "help_help": {"ko": "\t도움말 (help)", "en": "\thelp"},
    "help_quit": {"ko": "\t종료 (quit/exit)", "en": "\tquit"},
    "help_lang": {"ko": "\t언어 <ko|en> (language)", "en": "\tlanguage <ko|en>"},
    "help_receipt": {"ko": "\t영수증 (receipt)", "en": "\treceipt"},
    "menu_title": {"ko": "메뉴:", "en": "Menu:"},
    "order_cmds": {
        "ko": "주문 명령어: 생성(new), 선택(select), 추가(add), 삭제(remove), 조회(show), 취소(cancel)",
        "en": "Order commands: new, select, add, remove, show, cancel"
    },
    "order_created": {"ko": "주문 #{id}가 생성되었습니다.", "en": "Order #{id} has been created."},
    "order_not_found": {"ko": "주문을 찾을 수 없습니다.", "en": "Order not found."},
    "order_selected": {"ko": "주문 #{id}를 선택했습니다.", "en": "Selected order #{id}."},
    "no_order_selected": {
        "ko": "선택된 주문이 없습니다. 먼저 '주문 생성'을 사용하세요.",
        "en": "No order selected. Use 'order new' first."
    },
    "usage_order_add": {
        "ko": "사용법: 주문 추가 <메뉴_id> <수량> [옵션]",
        "en": "Usage: order add <menu_id> <qty> [options]"
    },
    "item_added": {"ko": "항목이 추가되었습니다.", "en": "Item added."},
    "item_removed": {"ko": "항목이 삭제되었습니다.", "en": "Item removed."},
    "order_canceled": {"ko": "주문 #{id}가 취소되었습니다.", "en": "Order #{id} has been canceled."},
    "unknown_order_cmd": {"ko": "알 수 없는 주문 명령어입니다.", "en": "Unknown order command."},
    "usage_orders_list": {
        "ko": "사용법: 주문목록 목록 [진행중|결제완료|취소]",
        "en": "Usage: orders list [open|paid|canceled]"
    },
    "no_orders": {"ko": "주문이 없습니다.", "en": "No orders."},
    "usage_pay": {"ko": "사용법: 결제 <방법> [금액]", "en": "Usage: pay <method> [amount]"},
    "pay_done": {"ko": "주문 #{id} 결제 완료 ({method}).", "en": "Order #{id} paid ({method})."},
    "order_header": {"ko": "주문 #{id} ({status})", "en": "Order #{id} ({status})"},
    "note": {"ko": "메모: {note}", "en": "Note: {note}"},
    "empty": {"ko": "  (비어 있음)", "en": "  (Empty)"},
    "total": {"ko": "합계: {total}", "en": "Total: {total}"},
    "missing_val": {"ko": "필수 값이 없습니다: {name}", "en": "Missing required value: {name}"},
    "invalid_val": {"ko": "잘못된 값: {name}", "en": "Invalid value: {name}"},
    "invalid_status": {
        "ko": "잘못된 상태입니다. 진행중, 결제완료, 취소 중에서 선택하세요.",
        "en": "Invalid status. Choose from open, paid, canceled."
    },
    "lang_changed": {"ko": "언어가 변경되었습니다.", "en": "Language changed."},
    "invalid_lang": {"ko": "지원하지 않는 언어입니다. (ko, en)", "en": "Unsupported language. (ko, en)"},
    "status_open": {"ko": "진행중", "en": "OPEN"},
    "status_paid": {"ko": "결제완료", "en": "PAID"},
    "status_canceled": {"ko": "취소", "en": "CANCELED"},
    "receipt_title": {"ko": "영 수 증", "en": "R E C E I P T"},
    "receipt_order_no": {"ko": "주문 번호: #{id}", "en": "Order No: #{id}"},
    "receipt_status": {"ko": "상태: {status}", "en": "Status: {status}"},
    "receipt_total": {"ko": "합계:", "en": "Total:"},
    "receipt_pay_method": {"ko": "결제 방법: {method}", "en": "Pay Method: {method}"},
    "receipt_pay_time": {"ko": "결제 일시: {time}", "en": "Pay Time: {time}"},
}

def _t(key: str, lang: str, **kwargs: Any) -> str:
    text = MESSAGES.get(key, {}).get(lang, key)
    if kwargs:
        return text.format(**kwargs)
    return text

def format_status(status: OrderStatus, lang: str) -> str:
    status_map = {
        OrderStatus.OPEN: _t("status_open", lang),
        OrderStatus.PAID: _t("status_paid", lang),
        OrderStatus.CANCELED: _t("status_canceled", lang),
    }
    return status_map.get(status, status.value)


def run_cli() -> int:
    store = KioskStore.with_default_menu()
    state = CLIState()

    print(_t("title", state.language))
    print(_t("welcome", state.language))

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
            print_help(state.language)
        elif command in {"메뉴", "menu"}:
            handle_menu(store, state)
        elif command in {"주문", "order"}:
            handle_order(store, state, args)
        elif command in {"주문목록", "orders"}:
            handle_orders(store, state, args)
        elif command in {"결제", "pay"}:
            handle_pay(store, state, args)
        elif command in {"언어", "language"}:
            handle_language(state, args)
        elif command in {"영수증", "receipt"}:
            handle_receipt(store, state)
        else:
            print(_t("unknown_command", state.language))
            
    print(_t("exit", state.language))
    return 0


def print_help(lang: str) -> None:
    print(_t("help_title", lang))
    for key in ["help_menu", "help_order_new", "help_order_select", "help_order_add",
                "help_order_remove", "help_order_show", "help_order_cancel", "help_orders_list",
                "help_pay", "help_lang", "help_receipt", "help_help", "help_quit"]:
        print(_t(key, lang))


def handle_menu(store: KioskStore, state: CLIState) -> None:
    print(_t("menu_title", state.language))
    for item in store.list_menu():
        description = f" - {item.description}" if item.description else ""
        print(
            f"\t{item.id}. {item.name} ({item.category}) - {format_money(item.price)}"
            f"{description}"
        )


def handle_language(state: CLIState, args: list[str]) -> None:
    if not args:
        print(_t("help_lang", state.language).strip())
        return
    
    new_lang = args[0].lower()
    if new_lang in {"ko", "en"}:
        state.language = new_lang
        print(_t("lang_changed", state.language))
    else:
        print(_t("invalid_lang", state.language))


def handle_receipt(store: KioskStore, state: CLIState) -> None:
    if state.current_order_id is None:
        print(_t("no_order_selected", state.language))
        return
    
    order = store.get_order(state.current_order_id)
    if order is None:
        print(_t("order_not_found", state.language))
        return

    lang = state.language
    print("=" * 36)
    print(_t("receipt_title", lang).center(36))
    print("=" * 36)
    print(_t("receipt_order_no", lang, id=order.id))
    print(_t("receipt_status", lang, status=format_status(order.status, lang)))
    print("-" * 36)

    for idx, item in enumerate(order.items, start=1):
        # 1. Americano x2                 7000
        #    [HOT, 샷추가]
        title = f"{idx}. {item.name} x{item.quantity}"
        price_str = f"{item.line_total}"
        # align right for price
        space_len = 36 - len(title) - len(price_str)
        if space_len < 1: space_len = 1
        print(f"{title}{' ' * space_len}{price_str}")
        if item.options:
            opts = f"   [{', '.join(item.options)}]"
            print(opts)
    
    print("-" * 36)
    total_title = _t("receipt_total", lang)
    total_str = f"{order.total}"
    space_len = 36 - len(total_title) - len(total_str)
    if space_len < 1: space_len = 1
    print(f"{total_title}{' ' * space_len}{total_str}")
    print("=" * 36)
    
    if order.payment:
        print(_t("receipt_pay_method", lang, method=order.payment.method))
        time_str = order.payment.paid_at.strftime("%Y-%m-%d %H:%M:%S")
        print(_t("receipt_pay_time", lang, time=time_str))
        print("=" * 36)


def handle_order(store: KioskStore, state: CLIState, args: list[str]) -> None:
    if not args:
        print(_t("order_cmds", state.language))
        return

    action, tail = args[0], args[1:]
    lang = state.language

    if action in {"생성", "new"}:
        note = " ".join(tail).strip() if tail else None
        order = store.create_order(note=note)
        state.current_order_id = order.id
        print(_t("order_created", lang, id=order.id))
    elif action in {"선택", "select"}:
        order_id = parse_int_arg(tail, "order_id", lang)
        if order_id is None:
            return
        order = store.get_order(order_id)
        if order is None:
            print(_t("order_not_found", lang))
            return
        state.current_order_id = order.id
        print(_t("order_selected", lang, id=order.id))
    elif action in {"추가", "add"}:
        if state.current_order_id is None:
            print(_t("no_order_selected", lang))
            return
        if len(tail) < 2:
            print(_t("usage_order_add", lang))
            return
        menu_id = parse_int_arg(tail[:1], "menu_id", lang)
        quantity = parse_int_arg(tail[1:2], "qty", lang)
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
        print(_t("item_added", lang))
    elif action in {"삭제", "remove"}:
        if state.current_order_id is None:
            print(_t("no_order_selected", lang))
            return
        line_index = parse_int_arg(tail, "line_index", lang)
        if line_index is None:
            return
        try:
            store.remove_item(state.current_order_id, line_index)
        except ValueError as exc:
            print(str(exc))
            return
        print(_t("item_removed", lang))
    elif action in {"조회", "show"}:
        if state.current_order_id is None:
            print(_t("no_order_selected", lang))
            return
        order = store.get_order(state.current_order_id)
        if order is None:
            print(_t("order_not_found", lang))
            return
        print_order(order, lang)
    elif action in {"취소", "cancel"}:
        if state.current_order_id is None:
            print(_t("no_order_selected", lang))
            return
        try:
            order = store.cancel_order(state.current_order_id)
        except ValueError as exc:
            print(str(exc))
            return
        print(_t("order_canceled", lang, id=order.id))
    else:
        print(_t("unknown_order_cmd", lang))


def handle_orders(store: KioskStore, state: CLIState, args: list[str]) -> None:
    lang = state.language
    if not args or args[0] not in {"list", "목록"}:
        print(_t("usage_orders_list", lang))
        return

    status = None
    if len(args) > 1:
        status = parse_status(args[1], lang)
        if status is None:
            return

    orders = store.list_orders(status)
    if not orders:
        print(_t("no_orders", lang))
        return

    for order in orders:
        print(
            f"  #{order.id} {format_status(order.status, lang)} - {format_money(order.total)}"
        )


def handle_pay(store: KioskStore, state: CLIState, args: list[str]) -> None:
    lang = state.language
    if state.current_order_id is None:
        print(_t("no_order_selected", lang))
        return
    if not args:
        print(_t("usage_pay", lang))
        return

    method = args[0]
    amount = None
    if len(args) > 1:
        amount = parse_int_arg(args[1:2], "amount", lang)
        if amount is None:
            return

    order = store.get_order(state.current_order_id)
    if order is None:
        print(_t("order_not_found", lang))
        return
    if amount is None:
        amount = order.total

    try:
        store.pay_order(order.id, method, amount)
    except ValueError as exc:
        print(str(exc))
        return

    print(_t("pay_done", lang, id=order.id, method=method))


def print_order(order: Order, lang: str) -> None:
    print(_t("order_header", lang, id=order.id, status=format_status(order.status, lang)))
    if order.note:
        print(_t("note", lang, note=order.note))
    if not order.items:
        print(_t("empty", lang))
        return

    for idx, item in enumerate(order.items, start=1):
        options = f" [{', '.join(item.options)}]" if item.options else ""
        print(
            f"  {idx}. {item.name}{options} x{item.quantity}"
            f" - {format_money(item.line_total)}"
        )
    print(_t("total", lang, total=format_money(order.total)))


def parse_int_arg(args: list[str], name: str, lang: str) -> int | None:
    if not args:
        print(_t("missing_val", lang, name=name))
        return None
    try:
        return int(args[0])
    except ValueError:
        print(_t("invalid_val", lang, name=name))
        return None


def parse_status(raw: str, lang: str) -> OrderStatus | None:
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
        print(_t("invalid_status", lang))
    return status
