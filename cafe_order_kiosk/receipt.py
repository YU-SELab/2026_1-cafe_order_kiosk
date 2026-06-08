from __future__ import annotations

import unicodedata
from datetime import datetime

from cafe_order_kiosk.models import Order, OrderStatus
from cafe_order_kiosk.utils import format_money

# 영수증 머리말에 찍을 가게 이름과, 영수증 한 줄의 기본 가로 폭(문자 칸 수).
STORE_NAME = "카페 주문 키오스크"
RECEIPT_WIDTH = 40

# 주문 상태(enum) 값을 영수증에 표시할 한글 문구로 바꾸는 매핑.
_STATUS_LABELS = {
    OrderStatus.OPEN: "진행중",
    OrderStatus.PAID: "결제완료",
    OrderStatus.CANCELED: "취소",
}


def display_width(text: str) -> int:
    """문자열이 터미널에서 차지하는 칸 수를 계산합니다.

    한글·한자 같은 전각 문자는 2칸, 그 외 문자는 1칸으로 셉니다.
    len()은 글자 수만 세므로, 한글이 섞인 줄에서 금액을 오른쪽 끝에
    정확히 맞추려면 이렇게 실제 표시 폭을 따로 구해야 합니다.
    """
    width = 0
    for char in text:
        # east_asian_width가 'W'(Wide)/'F'(Fullwidth)면 전각으로 보고 2칸 처리.
        width += 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
    return width


def _center(text: str, width: int) -> str:
    """text를 폭 width 안에서 가운데 정렬한 문자열을 돌려줍니다."""
    padding = max(0, width - display_width(text))
    left = padding // 2
    # 남는 칸이 홀수면 오른쪽에 한 칸 더 가도록 좌우를 나눕니다.
    return " " * left + text + " " * (padding - left)


def _row(label: str, value: str, width: int) -> str:
    """왼쪽 label, 오른쪽 value가 폭 width에 꽉 차도록 정렬한 한 줄을 만듭니다."""
    gap = width - display_width(label) - display_width(value)
    # 라벨과 값이 너무 길어 폭을 넘으면 정렬을 포기하고 최소 한 칸만 띄웁니다.
    if gap < 1:
        return f"{label} {value}"
    return f"{label}{' ' * gap}{value}"


def _format_dt(value: datetime) -> str:
    """datetime을 'YYYY-MM-DD HH:MM:SS' 형태의 문자열로 바꿉니다."""
    return value.strftime("%Y-%m-%d %H:%M:%S")


def _won(amount: int) -> str:
    """정수 금액을 천 단위 구분 기호가 붙은 '1,000원' 형태로 만듭니다."""
    return f"{format_money(amount)}원"


def render_receipt(
    order: Order,
    *,
    store_name: str = STORE_NAME,
    width: int = RECEIPT_WIDTH,
) -> str:
    """주문 하나를 출력용 텍스트 영수증 문자열로 만듭니다.

    주문 객체를 읽기만 하고 상태를 바꾸지 않으므로 기존 주문·결제
    로직과 충돌하지 않습니다. 진행중·결제완료·취소 등 어떤 상태든
    처리하며, 결제 정보(결제수단/금액)는 결제된 주문에만 덧붙입니다.
    """
    double = "=" * width  # 영수증 맨 위/아래 테두리
    single = "-" * width  # 구역을 나누는 구분선

    # 머리말: 위 테두리 → 가게 이름 → '영수증' 제목 → 구분선 순으로 쌓습니다.
    lines: list[str] = [double, _center(store_name, width), _center("영수증", width), single]

    # 주문 메타 정보(번호 / 상태 / 주문시각).
    status_label = _STATUS_LABELS.get(order.status, order.status.value)
    lines.append(_row("주문번호", f"#{order.id}", width))
    lines.append(_row("상태", status_label, width))
    lines.append(_row("주문시각", _format_dt(order.created_at), width))
    # 결제시각·메모는 값이 있을 때만 줄을 추가합니다.
    if order.paid_at is not None:
        lines.append(_row("결제시각", _format_dt(order.paid_at), width))
    if order.note:
        lines.append(_row("메모", order.note, width))

    lines.append(single)

    # 본문: 항목이 없으면 안내 문구만, 있으면 항목마다 두 줄씩 출력합니다.
    if not order.items:
        lines.append(_center("(주문 항목 없음)", width))
    else:
        total_quantity = 0
        for item in order.items:
            total_quantity += item.quantity
            # 첫 줄은 메뉴 이름(+옵션), 둘째 줄은 '수량 x 단가'와 줄 합계.
            name = item.name
            if item.options:
                name += f" [{', '.join(item.options)}]"
            lines.append(name)
            detail = f"  {item.quantity} x {_won(item.unit_price)}"
            lines.append(_row(detail, _won(item.line_total), width))
        lines.append(single)
        lines.append(_row("항목 수", str(total_quantity), width))

    lines.append(_row("합계", _won(order.total), width))

    # 결제가 끝난 주문에만 결제 내역 구역을 덧붙입니다.
    if order.payment is not None:
        lines.append(single)
        lines.append(_row("결제수단", order.payment.method, width))
        lines.append(_row("결제금액", _won(order.payment.amount), width))

    lines.append(double)
    lines.append(_center("이용해 주셔서 감사합니다", width))
    lines.append(double)

    return "\n".join(lines)
