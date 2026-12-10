"""csv_io.py - CSV 파일 가져오기/내보내기를 담당하는 파일"""

import csv
from pathlib import Path
from typing import Iterable, Iterator

from .errors import BudgetError
from .models import Transaction
from .validators import parse_amount, parse_date, parse_tags, parse_type

CSV_COLUMNS: list[str] = ["date", "type", "category", "amount", "memo", "tags"]
REQUIRED_COLUMNS: list[str] = ["date", "type", "category", "amount"]


def export_transactions(path: str, transactions: Iterable[Transaction]) -> int:
    """거래를 CSV로 한 줄씩 써요. 쓴 건수를 돌려줘요. (UTF-8, 헤더 포함)"""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with open(out, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_COLUMNS)
        for t in transactions:
            writer.writerow([t.date, t.type, t.category, t.amount, t.memo, ",".join(t.tags)])
            count += 1
    return count


def read_csv_rows(path: str) -> Iterator[tuple[int, dict[str, str]]]:
    """CSV 파일을 한 줄씩 읽어서 (줄 번호, 내용)을 하나씩 내보내요. (제너레이터)"""
    source = Path(path)
    if not source.is_file():
        raise BudgetError(
            f"CSV 파일을 찾을 수 없어요: {path}",
            "파일 이름과 위치를 다시 확인해 보세요. 예: import -from sample.csv",
        )

    with open(source, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise BudgetError(
                "CSV 파일이 비어 있어요.",
                "첫 줄에 헤더를 적어 주세요: " + ",".join(CSV_COLUMNS),
            )
        reader.fieldnames = [name.strip().lower() for name in reader.fieldnames]
        missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise BudgetError(
                f"CSV 헤더에 필수 열이 없어요: {', '.join(missing)}",
                "첫 줄을 이렇게 맞춰 주세요: " + ",".join(CSV_COLUMNS),
            )
        for row in reader:
            yield reader.line_num, row


def convert_csv_row(row: dict[str, str], known_categories: set[str]) -> dict:
    """CSV 한 줄을 검사하고, 거래를 만들 재료(딕셔너리)로 바꿔요.
    잘못된 값이 있으면 ValueError로 이유를 알려줘요."""
    date = parse_date(row.get("date") or "")
    type_ = parse_type(row.get("type") or "")
    amount = parse_amount(row.get("amount") or "")
    category = (row.get("category") or "").strip().lower()
    if category not in known_categories:
        raise ValueError(f"등록되지 않은 카테고리예요: '{category}'")
    return {
        "date": date,
        "type": type_,
        "category": category,
        "amount": amount,
        "memo": (row.get("memo") or "").strip(),
        "tags": parse_tags(row.get("tags") or ""),
    }