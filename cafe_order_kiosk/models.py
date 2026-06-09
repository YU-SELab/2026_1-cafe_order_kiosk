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
class ItemOption:
    """주문 항목의 세부 옵션 (예: 샷 추가, 사이즈 업)"""
    name: str          # 옵션 이름 (예: "샷", "사이즈")
    value: str         # 옵션 값 (예: "1", "Large")
    extra_price: int = 0  # 옵션에 따른 추가 금액


@dataclass
class OrderItem:
    menu_item_id: int
    name: str
    unit_price: int
    quantity: int
    options: list[ItemOption] = field(default_factory=list)

    @property
    def line_total(self) -> int:
        # (기본 가격 + 옵션당 추가 가격의 합) * 수량
        option_total = sum(opt.extra_price for opt in self.options)
        return (self.unit_price + option_total) * self.quantity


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