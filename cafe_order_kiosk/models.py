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
    def extra_charge(self) -> int:
        """[신규 기능] 선택된 옵션을 분석하여 추가 금액을 계산 (샷추가: 500원, 시럽추가: 300원)"""
        charge = 0
        for option in self.options:
            # 공백을 제거하고 매칭 확인
            opt_clean = option.replace(" ", "")
            if "샷추가" in opt_clean:
                charge += 500
            elif "시럽추가" in opt_clean:
                charge += 300
        return charge

    @property
    def line_total(self) -> int:
        """[신규 기능 반영] (기본 단가 + 옵션 추가금) * 수량으로 총액 계산"""
        return (self.unit_price + self.extra_charge) * self.quantity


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