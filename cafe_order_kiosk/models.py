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


# 쿠폰 뽑기로 획득하는 정률 할인 쿠폰
@dataclass(frozen=True)
class Coupon:
    name: str
    discount_rate: int  # 할인율(%)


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
    coupon: Coupon | None = None
    coupon_drawn: bool = False  # 뽑기 시도 여부. 꽝이어도 True

    @property
    def subtotal(self) -> int:
        return sum(item.line_total for item in self.items)

    @property
    def discount(self) -> int:
        if self.coupon is None:
            return 0
        # 원 단위 정수 유지를 위해 내림 처리
        return self.subtotal * self.coupon.discount_rate // 100

    @property
    def total(self) -> int:
        return self.subtotal - self.discount
