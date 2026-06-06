from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from cafe_order_kiosk.utils import utc_now


class OrderStatus(str, Enum):
    OPEN = "open"
    PAID = "paid"
    CANCELED = "canceled"


@dataclass(frozen=True)
class MenuItem:
    id: int
    name: str
    price: int
    category: str | None = None
    description: str | None = None
    is_available: bool = True


@dataclass
class OrderItem:
    menu_item_id: int
    name: str
    unit_price: int
    quantity: int
    options: list[str] = field(default_factory=list)

    @property
    def line_total(self) -> int:
        return self.unit_price * self.quantity


@dataclass(frozen=True)
class Payment:
    method: str
    amount: int
    paid_at: datetime


@dataclass
class Order:
    id: int
    items: list[OrderItem] = field(default_factory=list)
    status: OrderStatus = OrderStatus.OPEN
    created_at: datetime = field(default_factory=utc_now)
    paid_at: datetime | None = None
    canceled_at: datetime | None = None
    note: str | None = None
    payment: Payment | None = None

    @property
    def total(self) -> int:
        return sum(item.line_total for item in self.items)

    def generate_receipt(self) -> str:
        """현재 주문 내역을 영수증 형태의 문자열로 반환합니다."""
        status_map = {
            OrderStatus.OPEN: "진행중",
            OrderStatus.PAID: "결제완료",
            OrderStatus.CANCELED: "취소"
        }
        
        lines = []
        lines.append("=" * 36)
        lines.append(f"{'영 수 증':^32}")
        lines.append("=" * 36)
        lines.append(f"주문 번호 : {self.id}")
        lines.append(f"주문 상태 : {status_map.get(self.status, self.status.value)}")
        lines.append("-" * 36)
        lines.append(f"{'메뉴명':<14} {'수량':>4} {'금액':>10}")
        lines.append("-" * 36)
        
        for item in self.items:
            name_display = item.name[:14]
            lines.append(f"{name_display:<14} {item.quantity:>4} {item.line_total:>10,}원")
            
            if item.options:
                lines.append(f"  └ 옵션: {', '.join(item.options)}")
                
        lines.append("-" * 36)
        lines.append(f"{'총 합계 금액':<14} {self.total:>16,}원")
        
        if self.payment:
            lines.append(f"결제 수단 : {self.payment.method}")
            lines.append(f"결제 금액 : {self.payment.amount:>16,}원")
            
        lines.append("=" * 36)
        lines.append(f"{'이용해 주셔서 감사합니다':^28}")
        lines.append("=" * 36)
        
        return "\n".join(lines)