from __future__ import annotations

import shlex
from dataclasses import dataclass

from cafe_order_kiosk.models import MenuItem, OrderStatus
from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.utils import format_money


@dataclass
class CLIState:
    current_order_id: int | None = None


@dataclass(frozen=True)
class BaristaRecommendation:
    """추천된 메뉴와 사용자에게 보여줄 추천 이유를 함께 담습니다."""

    menu_item: MenuItem
    reason: str


# 각 키워드 묶음은 추천할 메뉴 id와 추천 이유로 연결됩니다.
RECOMMENDATION_RULES = {
    ("달달", "달달한", "단거", "달콤", "sweet"): (
        5,
        "달콤하고 부드러운 메뉴가 당길 때 잘 맞아요.",
    ),
    ("카페인적은", "카페인 적은", "저카페인", "디카페인", "밤에", "자기 전"): (
        6,
        "카페인이 부담될 때는 따뜻한 허브티가 가장 편해요.",
    ),
    ("피곤", "피곤함", "졸림", "졸려", "잠와", "잠온다", "밤샘", "tired"): (
        4,
        "피곤할 때는 진하고 차가운 콜드브루가 잘 어울려요.",
    ),
    ("공부", "공부용", "집중", "작업", "focus"): (
        4,
        "콜드브루는 오래 마시기 좋아서 집중할 때 잘 맞아요.",
    ),
    ("상큼", "상큼한", "시원", "시원한", "청량", "refresh"): (
        7,
        "상큼하고 가볍게 마시고 싶을 때는 레모네이드가 좋아요.",
    ),
    ("빵", "고소", "고소한", "아침", "breakfast"): (
        8,
        "고소한 빵이 당길 때는 버터 크루아상이 든든해요.",
    ),
    ("간식", "출출", "출출함", "가벼운", "snack"): (
        9,
        "가볍게 곁들이기에는 블루베리 머핀이 잘 맞아요.",
    ),
    ("디저트", "케이크", "진한", "축하", "dessert"): (
        10,
        "진한 디저트가 필요한 순간에는 치즈케이크가 딱이에요.",
    ),
    ("부드러운커피", "부드러운 커피", "라떼", "우유", "milk"): (
        2,
        "커피는 마시고 싶지만 부드러운 맛이 좋다면 라떼를 추천해요.",
    ),
}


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
        elif command in {"추천", "recommend"}:
            handle_recommend(store, args)
        elif command in {"추천주문생성", "recommend-new-order"}:
            handle_create_recommend_order(store, state, args)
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
    print("\t추천 <달달한|카페인 적은|피곤함|공부용|상큼한|빵|간식|디저트|라떼>")
    print("\t추천주문생성 <달달한|카페인 적은|피곤함|공부용|상큼한|빵|간식|디저트|라떼>")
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
        print(
            f"\t{item.id}. {item.name} ({item.category}) - {format_money(item.price)}"
            f"{description}"
        )


def handle_recommend(store: KioskStore, args: list[str]) -> None:
    """추천 키워드에 맞는 메뉴를 찾아 CLI에 출력합니다."""

    if not args:
        print("사용법: 추천 <달달한|카페인 적은|피곤함|공부용|상큼한|빵|간식|디저트|라떼>")
        return

    recommendation = get_barista_recommendation(store, args)
    if recommendation is None:
        print(
            "추천 키워드를 찾지 못했어요. "
            "달달한, 카페인 적은, 피곤함, 공부용, 상큼한, 빵, 간식, "
            "디저트, 라떼 중에서 골라주세요."
        )
        return

    item = recommendation.menu_item
    print_recommendation_card(
        title="바리스타 추천",
        recommendation=recommendation,
        lines=[f"주문 예시: 주문 추가 {item.id} 1"],
    )


def handle_create_recommend_order(
    store: KioskStore, state: CLIState, args: list[str]
) -> None:
    """추천 메뉴로 새 주문을 만들고 현재 주문으로 선택합니다."""

    if not args:
        print("사용법: 추천주문생성 <달달한|카페인 적은|피곤함|공부용|상큼한|빵|간식|디저트|라떼>")
        return

    result = create_order_with_barista_recommendation(store, args)
    if result is None:
        print(
            "추천 키워드를 찾지 못했어요. "
            "달달한, 카페인 적은, 피곤함, 공부용, 상큼한, 빵, 간식, "
            "디저트, 라떼 중에서 골라주세요."
        )
        return

    order_id, recommendation = result
    # 새로 만든 주문을 이후 조회/결제 명령의 대상 주문으로 사용합니다.
    state.current_order_id = order_id
    item = recommendation.menu_item

    print_recommendation_card(
        title="추천 주문 생성",
        recommendation=recommendation,
        lines=[
            f"주문 번호: #{order_id}",
            "추천메뉴를 바로 주문에 담아드릴게요.",
            f"추가 완료: {item.name} x1",
            "다음 단계: 주문 조회 또는 결제 카드",
        ],
    )


def get_barista_recommendation(
    store: KioskStore, keywords: list[str]
) -> BaristaRecommendation | None:
    """입력 키워드에 맞는 바리스타 추천을 반환합니다."""

    normalized = " ".join(keywords).strip().lower()
    compact = normalized.replace(" ", "")

    for aliases, recommendation in RECOMMENDATION_RULES.items():
        menu_item_id, reason = recommendation
        if any(
            matches_recommendation_alias(alias, normalized, compact)
            for alias in aliases
        ):
            menu_item = store.get_menu_item(menu_item_id)
            if menu_item is None or not menu_item.is_available:
                return None
            return BaristaRecommendation(menu_item, reason)

    return None


def create_order_with_barista_recommendation(
    store: KioskStore, keywords: list[str]
) -> tuple[int, BaristaRecommendation] | None:
    """추천 메뉴를 찾은 뒤 새 주문을 생성해 메뉴 1개를 담습니다."""

    recommendation = get_barista_recommendation(store, keywords)
    if recommendation is None:
        return None

    # 추천이 없으면 주문을 만들지 않고, 추천이 있을 때만 주문 상태를 변경합니다.
    order = store.create_order()
    store.add_item(order.id, recommendation.menu_item.id, quantity=1)
    return order.id, recommendation


def print_recommendation_card(
    title: str, recommendation: BaristaRecommendation, lines: list[str]
) -> None:
    """추천 결과를 터미널에서 읽기 쉬운 카드 형태로 출력합니다."""

    item = recommendation.menu_item
    print("========================================")
    print(f" {title}")
    print("----------------------------------------")
    print(f" 메뉴: {item.name}")
    print(f" 가격: {format_money(item.price)}")
    print(f" 이유: {recommendation.reason}")
    for line in lines:
        print(f" {line}")
    print("========================================")


def matches_recommendation_alias(alias: str, normalized: str, compact: str) -> bool:
    """추천 키워드가 입력에 포함되어 있는지 확인합니다."""

    compact_alias = alias.replace(" ", "")
    blocked_prefixes = ("안", "덜", "덜한", "덜하고", "별로")
    # "안달달한", "덜달달한"처럼 반대 의미가 붙은 표현은 추천에서 제외합니다.
    if any(f"{prefix}{compact_alias}" in compact for prefix in blocked_prefixes):
        return False
    return alias in normalized or compact_alias in compact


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
