"""services.py - 거래를 가지고 하는 '일'(조회, 검색, 요약 등)을 담당하는 파일"""

import heapq
from dataclasses import dataclass, field
from typing import Iterator

from .models import Transaction
from .storage import TransactionRepository


@dataclass
class MonthlySummary:
    """한 달치 요약 결과를 담는 틀"""

    month: str                      # 예: "2026-12"
    income: int = 0                 # 총 수입
    expense: int = 0                # 총 지출
    count: int = 0                  # 그 달 거래 건수
    expense_by_category: dict[str, int] = field(default_factory=dict)  # 카테고리별 지출 합계

    @property
    def balance(self) -> int:
        """잔액 = 총수입 - 총지출"""
        return self.income - self.expense


def recency_key(transaction: Transaction) -> tuple[str, int]:
    """최신순 기준이에요. 날짜가 최근일수록, 같은 날이면 id가 클수록 더 최신이에요."""
    return (transaction.date, transaction.id)


def latest_transactions(repo: TransactionRepository, limit: int) -> list[Transaction]:
    """가장 최신 거래 limit개를 최신순으로 돌려줘요.
    파일을 한 줄씩 읽으면서 limit개만 기억하므로 메모리를 아껴요."""
    return heapq.nlargest(limit, repo.iter_all(), key=recency_key)


def filter_transactions(
    transactions: Iterator[Transaction],
    date_from: str | None = None,
    date_to: str | None = None,
    category: str | None = None,
    type_: str | None = None,
    keyword: str | None = None,
    tag: str | None = None,
) -> Iterator[Transaction]:
    """조건에 맞는 거래만 하나씩 내보내요. (제너레이터)
    None인 조건은 '상관없음'이라는 뜻이라 검사하지 않아요."""
    keyword_lower = keyword.lower() if keyword else None
    tag_lower = tag.strip().lower() if tag else None

    for t in transactions:
        # 날짜는 'YYYY-MM-DD' 모양이라 글자끼리 비교해도 날짜 순서와 같아요.
        if date_from and t.date < date_from:
            continue
        if date_to and t.date > date_to:
            continue
        if category and t.category != category:
            continue
        if type_ and t.type != type_:
            continue
        if keyword_lower and keyword_lower not in t.memo.lower():
            continue
        if tag_lower and tag_lower not in [x.lower() for x in t.tags]:
            continue
        yield t


def search_transactions(
    repo: TransactionRepository,
    date_from: str | None = None,
    date_to: str | None = None,
    category: str | None = None,
    type_: str | None = None,
    keyword: str | None = None,
    tag: str | None = None,
    limit: int | None = None,
) -> list[Transaction]:
    """조건에 맞는 거래를 최신순으로 돌려줘요.
    걸러내기는 한 줄씩(스트리밍) 하고, 걸러진 결과만 모아서 정렬해요."""
    matches = filter_transactions(
        repo.iter_all(), date_from, date_to, category, type_, keyword, tag
    )
    if limit is None:
        return sorted(matches, key=recency_key, reverse=True)
    return heapq.nlargest(limit, matches, key=recency_key)


def summarize_month(repo: TransactionRepository, month: str) -> MonthlySummary:
    """그 달(YYYY-MM)의 수입/지출 합계를 계산해요.
    파일을 한 줄씩 읽으면서 합계만 더해요. (거래를 전부 모아두지 않아요)"""
    summary = MonthlySummary(month=month)
    for t in repo.iter_all():
        # "2026-12-10"은 "2026-12"로 시작하니까 그 달 거래예요.
        if not t.date.startswith(month):
            continue
        summary.count += 1
        if t.type == "income":
            summary.income += t.amount
        else:
            summary.expense += t.amount
            summary.expense_by_category[t.category] = (
                summary.expense_by_category.get(t.category, 0) + t.amount
            )
    return summary


def top_expense_categories(summary: MonthlySummary, top_n: int) -> list[tuple[str, int]]:
    """지출이 큰 카테고리 top_n개를 (카테고리, 금액) 모양으로 돌려줘요.
    금액이 같으면 이름순이에요."""
    ranked = sorted(
        summary.expense_by_category.items(),
        key=lambda item: (-item[1], item[0]),
    )
    return ranked[:top_n]