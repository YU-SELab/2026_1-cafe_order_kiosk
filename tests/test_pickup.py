import pytest

from cafe_order_kiosk.kiosk_store import KioskStore, is_valid_time
from cafe_order_kiosk.models import OrderStatus


class TestIsValidTime:
    def test_valid_time(self):
        assert is_valid_time("09:30") is True

    def test_valid_boundary_midnight(self):
        assert is_valid_time("00:00") is True

    def test_valid_boundary_end_of_day(self):
        assert is_valid_time("23:59") is True

    def test_invalid_hour_out_of_range(self):
        assert is_valid_time("24:00") is False

    def test_invalid_minute_out_of_range(self):
        assert is_valid_time("12:60") is False

    def test_invalid_format_no_colon(self):
        assert is_valid_time("1230") is False

    def test_invalid_format_letters(self):
        assert is_valid_time("ab:cd") is False


class TestSetPickupTime:
    def test_set_pickup_time_success(self):
        store = KioskStore.with_default_menu()
        order = store.create_order()
        store.add_item(order.id, menu_item_id=1, quantity=1)

        result = store.set_pickup_time(order.id, "14:30")

        assert result.pickup_time == "14:30"

    def test_set_pickup_time_on_paid_order_raises(self):
        store = KioskStore.with_default_menu()
        order = store.create_order()
        store.add_item(order.id, menu_item_id=1, quantity=1)
        store.pay_order(order.id, method="card", amount=3500)

        with pytest.raises(ValueError, match="Order is not open"):
            store.set_pickup_time(order.id, "14:30")

    def test_set_pickup_time_invalid_format_raises(self):
        store = KioskStore.with_default_menu()
        order = store.create_order()

        with pytest.raises(ValueError, match="Invalid time format"):
            store.set_pickup_time(order.id, "9:5")
