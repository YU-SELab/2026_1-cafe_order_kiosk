import pytest

from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.models import MenuItem, OrderStatus


def test_create_order_and_add_items_total() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order(note="hot")

    store.add_item(order.id, menu_item_id=1, quantity=2, options=["ice"])
    store.add_item(order.id, menu_item_id=2, quantity=1)

    order = store.get_order(order.id)
    assert order is not None
    assert order.total == 3500 * 2 + 4000
    assert order.status is OrderStatus.OPEN


def test_remove_item_updates_total() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.add_item(order.id, menu_item_id=2, quantity=1)
    store.remove_item(order.id, line_index=1)

    order = store.get_order(order.id)
    assert order is not None
    assert order.total == 4000


def test_pay_order_success() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    order = store.get_order(order.id)
    assert order is not None
    assert order.status is OrderStatus.PAID
    assert order.payment is not None
    assert order.payment.method == "card"


def test_pay_order_amount_mismatch() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)

    with pytest.raises(ValueError, match="Payment amount does not match total"):
        store.pay_order(order.id, method="card", amount=1000)


def test_cancel_paid_order_is_error() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    with pytest.raises(ValueError, match="Paid order cannot be canceled"):
        store.cancel_order(order.id)


# 상태별 주문 조회는 목록 화면의 기준이 되므로 필터와 정렬을 함께 고정합니다.
def test_list_orders_filters_by_status() -> None:
    store = KioskStore.with_default_menu()
    open_order = store.create_order()
    paid_order = store.create_order()
    canceled_order = store.create_order()

    store.add_item(paid_order.id, menu_item_id=1, quantity=1)
    store.pay_order(paid_order.id, method="card", amount=3500)
    store.cancel_order(canceled_order.id)

    assert [order.id for order in store.list_orders()] == [
        open_order.id,
        paid_order.id,
        canceled_order.id,
    ]
    assert [order.id for order in store.list_orders(OrderStatus.OPEN)] == [
        open_order.id
    ]
    assert [order.id for order in store.list_orders(OrderStatus.PAID)] == [
        paid_order.id
    ]
    assert [order.id for order in store.list_orders(OrderStatus.CANCELED)] == [
        canceled_order.id
    ]


# 0 이하 수량은 총액 계산을 왜곡하므로 주문 항목 생성 전에 차단합니다.
@pytest.mark.parametrize(
    ("quantity", "message"),
    [
        (0, "Quantity must be at least 1"),
        (-1, "Quantity must be at least 1"),
    ],
)
def test_add_item_rejects_non_positive_quantity(
    quantity: int, message: str
) -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    with pytest.raises(ValueError, match=message):
        store.add_item(order.id, menu_item_id=1, quantity=quantity)


# 메뉴 선택은 주문 생성 전 검증되어야 하므로 없는 메뉴와 비활성 메뉴를 함께 확인합니다.
def test_add_item_rejects_missing_and_unavailable_menu_items() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    with pytest.raises(ValueError, match="Menu item not found"):
        store.add_item(order.id, menu_item_id=999, quantity=1)

    unavailable_store = KioskStore(
        menu_items=[
            MenuItem(
                id=11,
                name="Seasonal Latte",
                price=5500,
                category="coffee",
                is_available=False,
            )
        ]
    )
    unavailable_order = unavailable_store.create_order()

    with pytest.raises(ValueError, match="Menu item is not available"):
        unavailable_store.add_item(unavailable_order.id, menu_item_id=11, quantity=1)


# 취소된 주문은 더 이상 수정 가능한 장바구니가 아니므로 변경성 동작을 막습니다.
def test_open_order_mutations_are_rejected_after_cancel() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.cancel_order(order.id)

    with pytest.raises(ValueError, match="Order is not open"):
        store.add_item(order.id, menu_item_id=2, quantity=1)
    with pytest.raises(ValueError, match="Order is not open"):
        store.remove_item(order.id, line_index=1)
    with pytest.raises(ValueError, match="Order is not open"):
        store.pay_order(order.id, method="card", amount=3500)


# 빈 주문 결제는 금액이 0이어도 유효한 판매가 아니므로 거부합니다.
def test_pay_order_rejects_empty_order() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    with pytest.raises(ValueError, match="Order has no items"):
        store.pay_order(order.id, method="card", amount=0)
