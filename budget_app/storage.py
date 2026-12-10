"""storage.py - 거래/카테고리/예산을 파일에 저장하고 읽어오는 '저장소' 파일"""

import json
import os
from dataclasses import replace
from pathlib import Path
from typing import Any, Iterable, Iterator

from .models import Transaction

DEFAULT_CATEGORIES: list[str] = ["food", "transport", "rent", "etc"]


def write_lines_safely(path: Path, lines: list[str]) -> None:
    """파일 전체를 안전하게 다시 써요.
    임시 파일에 먼저 다 쓴 뒤 교체해서, 쓰다가 멈춰도 원래 파일이 망가지지 않아요."""
    tmp_path = path.with_name(path.name + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        for line in lines:
            f.write(line + "\n")
    os.replace(tmp_path, path)  # 임시 파일을 진짜 파일 자리로 바꿔치기


class TransactionRepository:
    """transactions.jsonl 파일을 담당하는 저장소"""

    def __init__(self, data_dir: str = "data") -> None:
        # 저장 폴더와 파일 위치를 정해요.
        self.data_dir = Path(data_dir)
        self.path = self.data_dir / "transactions.jsonl"

        # 폴더나 파일이 없으면 자동으로 만들어요.
        self.data_dir.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.touch()

    def iter_all(self) -> Iterator[Transaction]:
        """파일을 한 줄씩 읽어서 거래를 하나씩 내보내요. (제너레이터)"""
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:  # 빈 줄은 건너뛰어요.
                    continue
                yield Transaction.from_dict(json.loads(line))

    def next_id(self) -> int:
        """새 거래에 붙일 번호를 계산해요. (지금 가장 큰 번호 + 1)"""
        max_id = 0
        for t in self.iter_all():
            if t.id > max_id:
                max_id = t.id
        return max_id + 1

    def add(self, transaction: Transaction) -> None:
        """거래 1건을 파일 맨 끝에 한 줄로 추가해요."""
        with open(self.path, "a", encoding="utf-8") as f:
            line = json.dumps(transaction.to_dict(), ensure_ascii=False)
            f.write(line + "\n")

    def add_many(self, transactions: Iterable[Transaction]) -> int:
        """거래 여러 건을 한 번에 추가해요. 추가한 건수를 돌려줘요."""
        count = 0
        with open(self.path, "a", encoding="utf-8") as f:
            for t in transactions:
                f.write(json.dumps(t.to_dict(), ensure_ascii=False) + "\n")
                count += 1
        return count

    def get(self, transaction_id: int) -> Transaction | None:
        """id로 거래 1건을 찾아요. 없으면 None이에요."""
        found = None
        for t in self.iter_all():
            if t.id == transaction_id:
                found = t
        return found

    def update(self, transaction_id: int, changes: dict[str, Any]) -> Transaction | None:
        """거래의 일부 값을 바꿔요. 바뀐 거래를 돌려주고, 없는 id면 None이에요."""
        if self.get(transaction_id) is None:
            return None

        updated: Transaction | None = None

        def generate() -> Iterator[Transaction]:
            nonlocal updated
            for t in self.iter_all():
                if t.id == transaction_id:
                    updated = replace(t, **changes)
                    yield updated
                else:
                    yield t

        self._rewrite(generate())
        return updated

    def delete(self, transaction_id: int) -> bool:
        """거래를 삭제해요. 없는 id면 False예요."""
        if self.get(transaction_id) is None:
            return False
        self._rewrite(t for t in self.iter_all() if t.id != transaction_id)
        return True

    def count_by_category(self) -> dict[str, int]:
        """카테고리별로 거래가 몇 건인지 세요."""
        counts: dict[str, int] = {}
        for t in self.iter_all():
            counts[t.category] = counts.get(t.category, 0) + 1
        return counts

    def replace_category(self, old: str, new: str) -> int:
        """old 카테고리를 쓰는 모든 거래를 new로 바꿔요. 바뀐 건수를 돌려줘요."""
        changed = 0

        def generate() -> Iterator[Transaction]:
            nonlocal changed
            for t in self.iter_all():
                if t.category == old:
                    changed += 1
                    yield replace(t, category=new)
                else:
                    yield t

        self._rewrite(generate())
        return changed

    def _rewrite(self, transactions: Iterable[Transaction]) -> None:
        """파일을 임시 파일에 먼저 다 쓰고, 끝나면 바꿔치기해요. (원자적 교체)"""
        tmp_path = self.path.with_name(self.path.name + ".tmp")
        with open(tmp_path, "w", encoding="utf-8") as f:
            for t in transactions:
                f.write(json.dumps(t.to_dict(), ensure_ascii=False) + "\n")
        os.replace(tmp_path, self.path)


class CategoryStore:
    """categories.jsonl 파일을 담당하는 저장소"""

    def __init__(self, data_dir: str = "data") -> None:
        self.data_dir = Path(data_dir)
        self.path = self.data_dir / "categories.jsonl"
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 파일이 없거나 비어 있으면 기본 카테고리를 만들어요.
        if not self.path.exists() or self.path.stat().st_size == 0:
            self._rewrite(DEFAULT_CATEGORIES)

    @staticmethod
    def normalize(name: str) -> str:
        """이름의 앞뒤 공백을 지우고 소문자로 통일해요."""
        return name.strip().lower()

    def iter_all(self) -> Iterator[str]:
        """카테고리 이름을 하나씩 내보내요. (제너레이터)"""
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                yield json.loads(line)["name"]

    def list_all(self) -> list[str]:
        """카테고리 전체를 리스트로 돌려줘요."""
        return list(self.iter_all())

    def exists(self, name: str) -> bool:
        """등록된 카테고리인지 확인해요."""
        return self.normalize(name) in self.list_all()

    def add(self, name: str) -> bool:
        """카테고리를 추가해요. 이미 있거나 빈 이름이면 False예요."""
        name = self.normalize(name)
        if not name or self.exists(name):
            return False
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"name": name}, ensure_ascii=False) + "\n")
        return True

    def remove(self, name: str) -> bool:
        """카테고리를 삭제해요. 없는 이름이면 False예요."""
        name = self.normalize(name)
        names = self.list_all()
        if name not in names:
            return False
        names.remove(name)
        self._rewrite(names)
        return True

    def _rewrite(self, names: list[str]) -> None:
        """카테고리 파일 전체를 다시 써요."""
        lines = [json.dumps({"name": n}, ensure_ascii=False) for n in names]
        write_lines_safely(self.path, lines)


class BudgetStore:
    """budgets.jsonl 파일을 담당하는 저장소 (한 달에 예산 1개)"""

    def __init__(self, data_dir: str = "data") -> None:
        self.data_dir = Path(data_dir)
        self.path = self.data_dir / "budgets.jsonl"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.touch()

    def load_all(self) -> dict[str, int]:
        """전체 예산을 {"2026-12": 300000} 모양으로 읽어요."""
        budgets: dict[str, int] = {}
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                data = json.loads(line)
                budgets[data["month"]] = int(data["amount"])
        return budgets

    def get(self, month: str) -> int | None:
        """그 달의 예산을 돌려줘요. 설정 안 했으면 None이에요."""
        return self.load_all().get(month)

    def set(self, month: str, amount: int) -> None:
        """그 달의 예산을 저장해요. 이미 있으면 새 금액으로 바꿔요."""
        budgets = self.load_all()
        budgets[month] = amount
        lines = [
            json.dumps({"month": m, "amount": a}, ensure_ascii=False)
            for m, a in sorted(budgets.items())
        ]
        write_lines_safely(self.path, lines)