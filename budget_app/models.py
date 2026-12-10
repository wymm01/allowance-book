"""models.py - 가계부 데이터의 '모양'을 정의하는 파일"""

from dataclasses import dataclass, field, asdict


@dataclass
class Transaction:
    """거래 1건(수입 또는 지출)을 담는 틀"""

    id: int                 # 거래 번호 (겹치지 않는 번호)
    type: str               # "income"(수입) 또는 "expense"(지출)
    date: str               # 날짜 "YYYY-MM-DD"
    amount: int             # 금액 (양수)
    category: str           # 카테고리 (예: food)
    memo: str = ""          # 메모 (선택)
    tags: list[str] = field(default_factory=list)  # 태그 (선택)

    def to_dict(self) -> dict:
        """파일에 저장하기 좋게 '딕셔너리'로 바꿔요."""
        return asdict(self)

    @staticmethod
    def from_dict(data: dict) -> "Transaction":
        """파일에서 읽은 딕셔너리를 Transaction으로 되돌려요."""
        return Transaction(
            id=int(data["id"]),
            type=data["type"],
            date=data["date"],
            amount=int(data["amount"]),
            category=data["category"],
            memo=data.get("memo", ""),
            tags=list(data.get("tags", [])),
        )