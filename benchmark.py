"""benchmark.py - 거래 10만 건일 때 각 작업이 얼마나 걸리는지 재보는 파일

실행:  python benchmark.py
임시 폴더에서만 실험하므로, 내 진짜 data 폴더는 건드리지 않아요.
"""

import random
import shutil
import tempfile
import time
from pathlib import Path
from typing import Callable, Iterator

from budget_app.models import Transaction
from budget_app.services import latest_transactions, search_transactions, summarize_month
from budget_app.storage import TransactionRepository

COUNT = 100_000
CATEGORIES = ["food", "transport", "rent", "etc"]


def fake_transactions(count: int) -> Iterator[Transaction]:
    """실험용 가짜 거래를 count개 만들어요."""
    random.seed(1)
    for i in range(1, count + 1):
        month = random.randint(1, 12)
        day = random.randint(1, 28)
        yield Transaction(
            id=i,
            type=random.choice(["income", "expense", "expense"]),
            date=f"2026-{month:02d}-{day:02d}",
            amount=random.randint(1000, 50000),
            category=random.choice(CATEGORIES),
            memo=f"memo {i}",
            tags=["bench"],
        )


def measure(label: str, func: Callable[[], object]) -> None:
    """func 를 실행하고 걸린 시간을 보여줘요."""
    start = time.perf_counter()
    func()
    print(f"{label:<40}{time.perf_counter() - start:>8.3f}초")


def main() -> None:
    temp_dir = Path(tempfile.mkdtemp(prefix="budget_bench_"))
    try:
        repo = TransactionRepository(str(temp_dir))
        print(f"=== 거래 {COUNT:,}건 성능 측정 ===")
        measure("데이터 생성 (add_many)", lambda: repo.add_many(fake_transactions(COUNT)))
        print("--- 조회 (파일 전체를 한 번 훑어요) ---")
        measure("list -limit 10", lambda: latest_transactions(repo, 10))
        measure("search -category food -q memo", lambda: search_transactions(
            repo, category="food", keyword="memo", limit=10))
        measure("summary -month 2026-06", lambda: summarize_month(repo, "2026-06"))
        print("--- 번호 계산 / 찾기 ---")
        measure("next_id (add 할 때마다 실행)", repo.next_id)
        measure("get(id) (update/delete 전에 실행)", lambda: repo.get(COUNT // 2))
        print("--- 파일 전체를 다시 쓰는 작업 ---")
        measure("update 1건", lambda: repo.update(COUNT // 2, {"memo": "changed"}))
        measure("delete 1건", lambda: repo.delete(COUNT // 2))
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()