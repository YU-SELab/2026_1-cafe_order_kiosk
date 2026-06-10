"""주문 입력값을 검증하고 정리하는 함수 모음.

외부(사용자 입력)에서 들어오는 수량, 옵션, 메모를 주문에 반영하기 전에
한 번 걸러서, 말도 안 되는 값(음수/과도하게 큰 수량, 제어 문자가 섞인 옵션,
너무 긴 메모 등)이 그대로 저장되는 걸 막는다. 순수 함수라 파일이나 저장소
없이도 단독으로 테스트할 수 있다.
"""

from __future__ import annotations

# 한 번에 담을 수 있는 양/개수/길이 상한. 비정상적으로 큰 입력은 막는다.
MAX_QUANTITY = 99
MAX_ITEMS_PER_ORDER = 50
MAX_OPTIONS_PER_ITEM = 10
MAX_OPTION_LENGTH = 30
MAX_NOTE_LENGTH = 100


class ValidationError(ValueError):
    """주문 입력값이 허용 범위를 벗어났을 때 발생. CLI 의 ValueError 처리에 잡힌다."""


def _has_control_char(text: str) -> bool:
    # 공백류(탭/개행)는 호출 전에 이미 정리되므로, 여기서는 \x00 같은
    # 비공백 제어 문자만 걸러낸다.
    return any(ord(ch) < 32 for ch in text)


def validate_quantity(quantity: int) -> int:
    # bool 은 int 의 하위 타입이라 따로 막아야 True/False 가 1/0 으로 새지 않는다.
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        raise ValidationError("수량은 정수여야 합니다.")
    if quantity < 1:
        raise ValidationError("수량은 1 이상이어야 합니다.")
    if quantity > MAX_QUANTITY:
        raise ValidationError(f"수량은 한 번에 최대 {MAX_QUANTITY}개까지 가능합니다.")
    return quantity


def clean_options(options: list[str] | None) -> list[str]:
    if not options:
        return []

    cleaned: list[str] = []
    seen: set[str] = set()
    for option in options:
        if not isinstance(option, str):
            raise ValidationError("옵션은 문자열이어야 합니다.")
        text = " ".join(option.split())
        if not text:
            continue  # 빈 옵션은 무시
        if _has_control_char(text):
            raise ValidationError("옵션에 제어 문자가 포함되어 있습니다.")
        if len(text) > MAX_OPTION_LENGTH:
            raise ValidationError(f"옵션이 너무 깁니다 (최대 {MAX_OPTION_LENGTH}자).")
        key = text.casefold()
        if key in seen:
            continue  # 같은 옵션은 한 번만
        seen.add(key)
        cleaned.append(text)

    if len(cleaned) > MAX_OPTIONS_PER_ITEM:
        raise ValidationError(f"옵션은 최대 {MAX_OPTIONS_PER_ITEM}개까지 가능합니다.")
    return cleaned


def clean_note(note: str | None) -> str | None:
    if note is None:
        return None
    text = " ".join(note.split())
    if not text:
        return None  # 공백뿐이면 메모 없음으로 취급
    if _has_control_char(text):
        raise ValidationError("메모에 제어 문자가 포함되어 있습니다.")
    if len(text) > MAX_NOTE_LENGTH:
        raise ValidationError(f"메모가 너무 깁니다 (최대 {MAX_NOTE_LENGTH}자).")
    return text
