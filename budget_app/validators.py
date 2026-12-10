"""validators.py - 사용자가 입력한 값이 올바른지 검사하는 파일"""

from datetime import datetime

VALID_TYPES: tuple[str, ...] = ("income", "expense")


def parse_date(text: str) -> str:
    """날짜를 검사해요. 올바르면 'YYYY-MM-DD' 모양으로 돌려줘요."""
    text = text.strip()
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        raise ValueError("날짜 형식이 올바르지 않아요. 예: 2026-12-10 (YYYY-MM-DD)") from None
    return parsed.strftime("%Y-%m-%d")


def parse_type(text: str) -> str:
    """타입을 검사해요. income(수입) 또는 expense(지출)만 가능해요."""
    value = text.strip().lower()
    if value not in VALID_TYPES:
        raise ValueError("타입은 income(수입) 또는 expense(지출) 중 하나여야 해요.")
    return value


def parse_amount(text: str) -> int:
    """금액을 검사해요. 0보다 큰 정수만 가능해요. (5,000처럼 쉼표는 허용해요)"""
    cleaned = text.strip().replace(",", "")
    try:
        amount = int(cleaned)
    except ValueError:
        raise ValueError("금액은 숫자로 입력해 주세요. 예: 5000") from None
    if amount <= 0:
        raise ValueError("금액은 0보다 큰 숫자여야 해요. 예: 5000")
    return amount


def parse_tags(text: str) -> list[str]:
    """'a, b, c' 같은 글자를 ['a', 'b', 'c'] 리스트로 바꿔요. 비어 있으면 []예요."""
    return [tag.strip() for tag in text.split(",") if tag.strip()]