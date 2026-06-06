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

    #None이면 수량 제한이 없는 메뉴
    stock_quantity: int | None = None

    #관리자가 직접 품절 처리했는지 여부
    is_manually_sold_out: bool = False

    #실제 품절 여부 판단
    @property
    def is_sold_out(self) -> bool:
        """주문할 수 없는 품절 상태인지 반환합니다."""
        return (
            not self.is_available
            or self.is_manually_sold_out
            or self.stock_quantity == 0
        )

    #수량 제한 없는 메뉴인지 확인
    @property
    def has_unlimited_stock(self) -> bool:
        return self.stock_quantity is None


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
