from __future__ import annotations

from datetime import datetime, timezone
import re


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def format_money(amount: int) -> str:
    return f"{amount:,}"


def is_valid_receipt_number(receipt_type: str, number: str) -> bool:
    if receipt_type == "개인":
        # 휴대폰 번호(XXX-XXXX-XXXX) 형식 검증
        pattern = r"^\d{3}-\d{3,4}-\d{4}$"
        return re.match(pattern, number) is not None
    elif receipt_type == "사업자":
        # 사업자 등록 번호(XXX-XX-XXXXX) 형식 검증
        pattern = r"^\d{3}-\d{2}-\d{5}$"
        return re.match(pattern, number) is not None
    return False