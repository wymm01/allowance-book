"""validators.py - 사용자가 입력한 값이 올바른지 검사하는 파일"""

import argparse
from datetime import datetime

from .errors import BudgetError

VALID_TYPES: tuple[str, ...] = ("income", "expense")


# ---------------------------------------------------------------
# 1) 값 1개를 검사하는 함수들
# ---------------------------------------------------------------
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


# ---------------------------------------------------------------
# 2) 명령 전체(args)를 검사하는 함수들
#    decorators.py 의 @validate_args(...) 에 끼워서 사용해요.
# ---------------------------------------------------------------
def check_date_order(args: argparse.Namespace) -> None:
    """-from 날짜가 -to 날짜보다 늦으면 오류를 내요."""
    date_from = getattr(args, "date_from", None)
    date_to = getattr(args, "date_to", None)
    if date_from and date_to and date_from > date_to:
        raise BudgetError(
            "-from 날짜가 -to 날짜보다 늦어요.",
            "두 날짜의 순서를 바꿔서 다시 입력해 보세요. 예: -from 2026-12-01 -to 2026-12-31",
        )


def check_export_period(args: argparse.Namespace) -> None:
    """export 는 -month 또는 -from/-to 중 하나의 기간 조건이 꼭 필요해요."""
    if args.month and (args.date_from or args.date_to):
        raise BudgetError(
            "-month 와 -from/-to 는 함께 쓸 수 없어요.",
            "둘 중 하나만 골라 다시 입력해 보세요.",
        )
    if not (args.month or args.date_from or args.date_to):
        raise BudgetError(
            "내보낼 기간이 필요해요.",
            "-month 2026-12 또는 -from 2026-12-01 -to 2026-12-31 처럼 기간을 알려주세요.",
        )
    check_date_order(args)


def check_update_has_changes(args: argparse.Namespace) -> None:
    """update 는 바꿀 항목이 하나 이상 있어야 해요."""
    options = (args.date, args.type, args.category, args.amount, args.memo, args.tags)
    if all(option is None for option in options):
        raise BudgetError(
            "바꿀 내용이 없어요.",
            "-date, -type, -category, -amount, -memo, -tags 중 하나 이상을 함께 입력해 주세요.",
        )