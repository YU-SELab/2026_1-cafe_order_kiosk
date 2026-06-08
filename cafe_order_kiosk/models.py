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
    
@dataclass  
class Receipt:
    order_id: int
    items: list[OrderItem]
    payment: Payment
    order_created_at: datetime

    def print_receipt(self) -> None:
        print("\n" + "=" * 40)
        print("         ** 영수증 **".center(40))
        print("=" * 40)
        print(f"주문 번호: #{self.order_id}")
        print(f"주문 시간: {self.order_created_at.strftime('%Y-%m-%d %H:%M:%S')}")
        print("-" * 40)
        
        print("상품명          수량   단가      소계")
        print("-" * 40)
        for item in self.items:
            options_str = f" [{', '.join(item.options)}]" if item.options else ""
            print(f"{item.name}{options_str}")
            print(f"              {item.quantity:3d}x {item.unit_price:6,d}원 = {item.line_total:7,d}원")
        
        print("-" * 40)
        print(f"총액:                         {self.payment.amount:7,d}원")
        print(f"결제 방법: {self.payment.method}")
        print(f"결제 시간: {self.payment.paid_at.strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 40)
        print("       감사합니다! 다시 방문해주세요.".center(40))
        print("=" * 40 + "\n")