"""storage.py - 거래/카테고리/예산을 파일에 저장하고 읽어오는 '저장소' 파일"""

import json
import os
import shutil
import time
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Any, Iterable, Iterator

from .errors import BudgetError
from .models import Transaction

DEFAULT_CATEGORIES: list[str] = ["food", "transport", "rent", "etc"]

LOCK_TIMEOUT_SECONDS: float = 5.0   # 다른 작업이 끝나기를 최대 몇 초 기다릴지
LOCK_STALE_SECONDS: float = 60.0    # 이 시간보다 오래된 자물쇠는 '버려진 것'으로 봐요


@contextmanager
def file_lock(data_dir: Path) -> Iterator[None]:
    """저장 폴더에 자물쇠 파일(.lock)을 걸어서, 동시에 두 곳에서 파일을 고치지 못하게 막아요.
    사용 예:  with file_lock(self.data_dir): ... (이 안에서만 파일을 수정해요)"""
    lock_path = data_dir / ".lock"
    deadline = time.monotonic() + LOCK_TIMEOUT_SECONDS

    while True:
        try:
            # O_EXCL: 파일이 이미 있으면 실패해요. (= 누가 이미 자물쇠를 잡고 있다는 뜻)
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            break
        except FileExistsError:
            try:
                age = time.time() - lock_path.stat().st_mtime
            except FileNotFoundError:
                continue  # 그 사이에 자물쇠가 풀렸어요. 다시 시도!
            if age > LOCK_STALE_SECONDS:
                lock_path.unlink(missing_ok=True)  # 프로그램이 꺼지며 남은 낡은 자물쇠를 치워요.
                continue
            if time.monotonic() >= deadline:
                raise BudgetError(
                    "다른 작업이 데이터 파일을 사용 중이에요.",
                    "잠시 후 다시 시도해 보세요. 계속 안 되면 data 폴더의 .lock 파일을 지워도 돼요.",
                ) from None
            time.sleep(0.1)

    try:
        yield
    finally:
        lock_path.unlink(missing_ok=True)


def backup_file(path: Path) -> None:
    """파일을 바꾸기 직전의 모습을 '파일이름.bak' 으로 한 벌 남겨둬요."""
    if path.exists() and path.stat().st_size > 0:
        shutil.copy2(path, path.with_name(path.name + ".bak"))


def write_lines_safely(path: Path, lines: Iterable[str]) -> None:
    """파일 전체를 안전하게 다시 써요.
    1) 임시 파일(.tmp)에 먼저 다 쓰고  2) 기존 파일을 .bak 으로 백업한 뒤  3) 한 번에 교체해요.
    중간에 멈춰도 원래 파일은 망가지지 않고, 실패하면 임시 파일은 지워져요."""
    tmp_path = path.with_name(path.name + ".tmp")
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            for line in lines:
                f.write(line + "\n")
        backup_file(path)
        os.replace(tmp_path, path)  # 임시 파일을 진짜 파일 자리로 바꿔치기
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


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

    def add(self, transaction: Transaction) -> Transaction:
        """거래 1건을 파일 맨 끝에 한 줄로 추가해요.
        id는 자물쇠를 잡은 상태에서 새로 정해요. (동시에 저장해도 번호가 겹치지 않아요)
        최종 id가 들어간 거래를 돌려줘요."""
        with file_lock(self.data_dir):
            saved = replace(transaction, id=self.next_id())
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(saved.to_dict(), ensure_ascii=False) + "\n")
        return saved

    def add_many(self, transactions: Iterable[Transaction]) -> int:
        """거래 여러 건을 한 번에 추가해요. 추가한 건수를 돌려줘요.
        id는 자물쇠 안에서 이어지는 번호로 새로 정해요."""
        count = 0
        with file_lock(self.data_dir):
            first_id = self.next_id()
            with open(self.path, "a", encoding="utf-8") as f:
                for t in transactions:
                    saved = replace(t, id=first_id + count)
                    f.write(json.dumps(saved.to_dict(), ensure_ascii=False) + "\n")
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
        with file_lock(self.data_dir):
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
        with file_lock(self.data_dir):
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

        with file_lock(self.data_dir):
            self._rewrite(generate())
        return changed

    def _rewrite(self, transactions: Iterable[Transaction]) -> None:
        """거래 전체를 안전하게 다시 써요. (임시 파일 + 백업 + 교체)
        반드시 file_lock 안에서 불러야 해요."""
        write_lines_safely(
            self.path,
            (json.dumps(t.to_dict(), ensure_ascii=False) for t in transactions),
        )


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
        with file_lock(self.data_dir):
            if not name or self.exists(name):
                return False
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"name": name}, ensure_ascii=False) + "\n")
            return True

    def remove(self, name: str) -> bool:
        """카테고리를 삭제해요. 없는 이름이면 False예요."""
        name = self.normalize(name)
        with file_lock(self.data_dir):
            names = self.list_all()
            if name not in names:
                return False
            names.remove(name)
            self._rewrite(names)
            return True

    def _rewrite(self, names: list[str]) -> None:
        """카테고리 파일 전체를 안전하게 다시 써요."""
        write_lines_safely(
            self.path,
            (json.dumps({"name": n}, ensure_ascii=False) for n in names),
        )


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
        with file_lock(self.data_dir):
            budgets = self.load_all()
            budgets[month] = amount
            write_lines_safely(
                self.path,
                (
                    json.dumps({"month": m, "amount": a}, ensure_ascii=False)
                    for m, a in sorted(budgets.items())
                ),
            )