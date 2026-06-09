from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

USD_KRW_RATE = Decimal("1524")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def format_money(amount: int) -> str:
    return f"{amount:,}"


def won_to_usd(amount: int) -> Decimal:
    return (Decimal(amount) / USD_KRW_RATE).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def format_usd(amount: Decimal) -> str:
    return f"${amount:,.2f}"
