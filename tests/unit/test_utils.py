from decimal import Decimal

from cafe_order_kiosk.utils import format_usd, won_to_usd


def test_won_to_usd_uses_fixed_exchange_rate() -> None:
    assert won_to_usd(1524) == Decimal("1.00")
    assert won_to_usd(3500) == Decimal("2.30")


def test_format_usd() -> None:
    assert format_usd(Decimal("2.30")) == "$2.30"
