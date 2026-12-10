"""cli.py - 터미널 명령어를 받아서 실행하는 '창구' 파일"""

import argparse
from datetime import datetime
from typing import Any, Callable

from .csv_io import convert_csv_row, export_transactions, read_csv_rows
from .decorators import handle_errors, log_command, timed
from .errors import BudgetError
from .models import Transaction
from .services import (
    filter_transactions,
    latest_transactions,
    search_transactions,
    summarize_month,
    top_expense_categories,
)
from .storage import BudgetStore, CategoryStore, TransactionRepository
from .validators import parse_amount, parse_date, parse_tags, parse_type


# ---------------------------------------------------------------
# 공통 도우미 함수
# ---------------------------------------------------------------
def ask(prompt: str, parser: Callable[[str], Any]) -> Any:
    """올바른 값이 들어올 때까지 계속 다시 물어봐요."""
    while True:
        try:
            return parser(input(prompt))
        except ValueError as error:
            print(f"  ⚠ {error}")


def ask_category(categories: CategoryStore) -> str:
    """등록된 카테고리만 받아요. 없는 이름이면 등록할지 물어봐요."""
    while True:
        name = CategoryStore.normalize(input(f"카테고리 {categories.list_all()}: "))
        if not name:
            print("  ⚠ 카테고리를 입력해 주세요.")
            continue
        if categories.exists(name):
            return name
        print(f"  ⚠ '{name}' 카테고리는 아직 없어요.")
        answer = input(f"  '{name}'을(를) 새 카테고리로 등록할까요? (y/n): ")
        if answer.strip().lower() == "y":
            categories.add(name)
            return name


def positive_int(text: str) -> int:
    """-limit, -top, -id 같은 옵션용이에요. 1 이상의 정수만 허용해요."""
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}'은(는) 숫자가 아니에요. 예: 5") from None
    if value < 1:
        raise argparse.ArgumentTypeError("1 이상의 숫자를 입력해 주세요. 예: 5")
    return value


def date_arg(text: str) -> str:
    """-from, -to, -date 같은 날짜 옵션용이에요. 날짜 형식을 검사해요."""
    try:
        return parse_date(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def month_arg(text: str) -> str:
    """-month 옵션용이에요. 'YYYY-MM' 형식을 검사해요."""
    try:
        parsed = datetime.strptime(text.strip(), "%Y-%m")
    except ValueError:
        raise argparse.ArgumentTypeError(
            "월 형식이 올바르지 않아요. 예: 2026-12 (YYYY-MM)"
        ) from None
    return parsed.strftime("%Y-%m")


def amount_arg(text: str) -> int:
    """-amount 옵션용이에요. 0보다 큰 정수만 허용해요."""
    try:
        return parse_amount(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def check_date_range(date_from: str | None, date_to: str | None) -> None:
    """시작 날짜가 끝 날짜보다 늦으면 오류를 내요."""
    if date_from and date_to and date_from > date_to:
        raise BudgetError(
            "-from 날짜가 -to 날짜보다 늦어요.",
            "두 날짜의 순서를 바꿔서 다시 입력해 보세요. 예: -from 2026-12-01 -to 2026-12-31",
        )


def format_transaction(t: Transaction) -> str:
    """거래 1건을 한 줄 글자로 예쁘게 바꿔요."""
    sign = "+" if t.type == "income" else "-"
    line = f"[{t.id:>3}] {t.date}  {t.type:<7} {t.category:<10} {sign}{t.amount:>10,}원"
    if t.memo:
        line += f"  {t.memo}"
    if t.tags:
        line += "  " + " ".join(f"#{tag}" for tag in t.tags)
    return line


def print_budget_status(budget: int | None, expense: int) -> None:
    """예산 대비 사용률과 초과 경고를 보여줘요."""
    print()
    if budget is None:
        print("예산: 설정 안 됨 (budget set -month YYYY-MM -amount 금액 으로 설정해 보세요)")
        return

    usage = expense / budget * 100
    print(f"예산    : {budget:>12,}원")
    print(f"사용률  : {usage:>11.1f}%")
    if expense > budget:
        print(f"⚠ 경고: 예산을 {expense - budget:,}원 초과했어요!")
    else:
        print(f"남은 예산: {budget - expense:,}원")


# ---------------------------------------------------------------
# 거래 명령: add / list / search / update / delete
# ---------------------------------------------------------------
@handle_errors
@log_command
def cmd_add(args: argparse.Namespace) -> int:
    """add 명령: 질문에 답하면 거래 1건이 저장돼요."""
    repo = TransactionRepository(args.data_dir)
    categories = CategoryStore(args.data_dir)

    print("=== 거래 추가 ===")
    date = ask("날짜 (YYYY-MM-DD, 예: 2026-12-10): ", parse_date)
    type_ = ask("타입 (income=수입 / expense=지출): ", parse_type)
    category = ask_category(categories)
    amount = ask("금액 (양수, 예: 5000): ", parse_amount)
    memo = input("메모 (선택, 없으면 Enter): ").strip()
    tags = parse_tags(input("태그 (선택, 쉼표로 구분, 없으면 Enter): "))

    transaction = Transaction(
        id=repo.next_id(),
        type=type_,
        date=date,
        amount=amount,
        category=category,
        memo=memo,
        tags=tags,
    )
    repo.add(transaction)
    print(f"✅ 저장했어요! 거래 id: {transaction.id}")
    return 0


@handle_errors
@log_command
@timed
def cmd_list(args: argparse.Namespace) -> int:
    """list 명령: 최신 거래를 최신순으로 보여줘요."""
    repo = TransactionRepository(args.data_dir)
    transactions = latest_transactions(repo, args.limit)

    if not transactions:
        print("거래 내역이 없어요. 'python -m budget_app add'로 먼저 추가해 보세요.")
        return 0

    print(f"=== 최근 거래 {len(transactions)}건 (최신순) ===")
    for t in transactions:
        print(format_transaction(t))
    return 0


@handle_errors
@log_command
@timed
def cmd_search(args: argparse.Namespace) -> int:
    """search 명령: 조건에 맞는 거래를 최신순으로 보여줘요."""
    check_date_range(args.date_from, args.date_to)

    repo = TransactionRepository(args.data_dir)
    category = CategoryStore.normalize(args.category) if args.category else None

    results = search_transactions(
        repo,
        date_from=args.date_from,
        date_to=args.date_to,
        category=category,
        type_=args.type,
        keyword=args.q,
        tag=args.tag,
        limit=args.limit,
    )

    if not results:
        print("조건에 맞는 거래가 없어요. 조건을 바꿔서 다시 검색해 보세요.")
        return 0

    print(f"=== 검색 결과 {len(results)}건 (최신순) ===")
    for t in results:
        print(format_transaction(t))
    return 0


@handle_errors
@log_command
def cmd_update(args: argparse.Namespace) -> int:
    """update 명령(옵션 방식): 바꾸고 싶은 항목만 옵션으로 적어요."""
    changes: dict[str, Any] = {}
    if args.date is not None:
        changes["date"] = args.date
    if args.type is not None:
        changes["type"] = args.type
    if args.amount is not None:
        changes["amount"] = args.amount
    if args.memo is not None:
        changes["memo"] = args.memo.strip()
    if args.tags is not None:
        changes["tags"] = args.tags
    if args.category is not None:
        category = CategoryStore.normalize(args.category)
        if not CategoryStore(args.data_dir).exists(category):
            raise BudgetError(
                f"'{category}' 카테고리는 등록되어 있지 않아요.",
                f"먼저 'category add {category}'로 등록하거나, 'category list'로 목록을 확인해 보세요.",
            )
        changes["category"] = category

    if not changes:
        raise BudgetError(
            "바꿀 내용이 없어요.",
            "-date, -type, -category, -amount, -memo, -tags 중 하나 이상을 함께 입력해 주세요.",
        )

    repo = TransactionRepository(args.data_dir)
    updated = repo.update(args.transaction_id, changes)
    if updated is None:
        raise BudgetError(
            f"id {args.transaction_id}번 거래를 찾을 수 없어요.",
            "'python -m budget_app list'로 존재하는 id를 확인해 보세요.",
        )

    print(f"✅ id {updated.id}번 거래를 수정했어요.")
    print(format_transaction(updated))
    return 0


@handle_errors
@log_command
def cmd_delete(args: argparse.Namespace) -> int:
    """delete 명령: id로 거래를 삭제해요."""
    repo = TransactionRepository(args.data_dir)
    if not repo.delete(args.transaction_id):
        raise BudgetError(
            f"id {args.transaction_id}번 거래를 찾을 수 없어요.",
            "'python -m budget_app list'로 존재하는 id를 확인해 보세요.",
        )
    print(f"✅ id {args.transaction_id}번 거래를 삭제했어요.")
    return 0


# ---------------------------------------------------------------
# 요약 / 예산 명령: summary / budget
# ---------------------------------------------------------------
@handle_errors
@log_command
@timed
def cmd_summary(args: argparse.Namespace) -> int:
    """summary 명령: 한 달치 수입/지출/잔액, 예산 사용률, 카테고리별 지출 TOP N을 보여줘요."""
    repo = TransactionRepository(args.data_dir)
    budgets = BudgetStore(args.data_dir)
    summary = summarize_month(repo, args.month)

    if summary.count == 0:
        print(f"=== {args.month} 월별 요약 ===")
        print("데이터 없음: 이 달에는 거래 내역이 없어요.")
        return 0

    print(f"=== {args.month} 월별 요약 (거래 {summary.count}건) ===")
    print(f"총 수입 : {summary.income:>12,}원")
    print(f"총 지출 : {summary.expense:>12,}원")
    print(f"잔액    : {summary.balance:>12,}원")

    print_budget_status(budgets.get(args.month), summary.expense)

    top = top_expense_categories(summary, args.top)
    print()
    if not top:
        print("이 달에는 지출 내역이 없어요.")
        return 0

    print(f"--- 카테고리별 지출 TOP {len(top)} ---")
    for rank, (category, amount) in enumerate(top, start=1):
        share = amount / summary.expense * 100
        print(f"{rank}. {category:<10} {amount:>12,}원  ({share:.1f}%)")
    return 0


@handle_errors
@log_command
def cmd_budget_set(args: argparse.Namespace) -> int:
    """budget set 명령: 그 달 예산을 저장해요."""
    budgets = BudgetStore(args.data_dir)
    budgets.set(args.month, args.amount)
    print(f"✅ {args.month} 예산을 {args.amount:,}원으로 저장했어요.")
    return 0


@handle_errors
@log_command
def cmd_budget_show(args: argparse.Namespace) -> int:
    """budget show 명령: 저장된 예산을 보여줘요."""
    budgets = BudgetStore(args.data_dir)

    if args.month:
        amount = budgets.get(args.month)
        if amount is None:
            print(f"{args.month} 예산이 아직 없어요. 'budget set -month {args.month} -amount 금액'으로 설정해 보세요.")
        else:
            print(f"{args.month} 예산: {amount:,}원")
        return 0

    all_budgets = budgets.load_all()
    if not all_budgets:
        print("저장된 예산이 없어요. 'budget set -month YYYY-MM -amount 금액'으로 설정해 보세요.")
        return 0

    print("=== 저장된 월별 예산 ===")
    for month, amount in sorted(all_budgets.items()):
        print(f"{month}  {amount:>12,}원")
    return 0


# ---------------------------------------------------------------
# 카테고리 명령: category add / list / remove
# ---------------------------------------------------------------
@handle_errors
@log_command
def cmd_category_add(args: argparse.Namespace) -> int:
    """category add 명령: 새 카테고리를 등록해요."""
    categories = CategoryStore(args.data_dir)
    name = CategoryStore.normalize(args.name)
    if not name:
        raise BudgetError("카테고리 이름이 비어 있어요.", "예: category add study")
    if categories.exists(name):
        raise BudgetError(
            f"'{name}' 카테고리는 이미 있어요.",
            "'category list'로 등록된 카테고리를 확인해 보세요.",
        )
    categories.add(name)
    print(f"✅ '{name}' 카테고리를 추가했어요.")
    return 0


@handle_errors
@log_command
def cmd_category_list(args: argparse.Namespace) -> int:
    """category list 명령: 카테고리와 사용 건수를 보여줘요."""
    categories = CategoryStore(args.data_dir)
    counts = TransactionRepository(args.data_dir).count_by_category()

    names = categories.list_all()
    print(f"=== 카테고리 {len(names)}개 ===")
    for name in names:
        print(f"- {name:<12} (거래 {counts.get(name, 0)}건)")
    return 0


@handle_errors
@log_command
def cmd_category_remove(args: argparse.Namespace) -> int:
    """category remove 명령: 카테고리를 삭제해요. 사용 중이면 막거나 대체 카테고리로 바꿔요."""
    categories = CategoryStore(args.data_dir)
    repo = TransactionRepository(args.data_dir)
    name = CategoryStore.normalize(args.name)

    if not categories.exists(name):
        raise BudgetError(
            f"'{name}' 카테고리는 없어요.",
            "'category list'로 등록된 카테고리를 확인해 보세요.",
        )

    used = repo.count_by_category().get(name, 0)
    if used > 0:
        if not args.replace_with:
            raise BudgetError(
                f"'{name}' 카테고리를 쓰는 거래가 {used}건 있어서 삭제할 수 없어요.",
                f"대체할 카테고리를 함께 알려주세요. 예: category remove {name} -replace-with etc",
            )
        new_name = CategoryStore.normalize(args.replace_with)
        if new_name == name:
            raise BudgetError(
                "삭제할 카테고리와 대체 카테고리가 같아요.",
                "-replace-with 에는 다른 카테고리를 적어 주세요.",
            )
        if not categories.exists(new_name):
            raise BudgetError(
                f"대체 카테고리 '{new_name}'이(가) 등록되어 있지 않아요.",
                "'category list'로 확인하거나 'category add'로 먼저 등록해 주세요.",
            )
        changed = repo.replace_category(name, new_name)
        print(f"🔁 거래 {changed}건의 카테고리를 '{name}' → '{new_name}'(으)로 바꿨어요.")

    categories.remove(name)
    print(f"✅ '{name}' 카테고리를 삭제했어요.")
    return 0


# ---------------------------------------------------------------
# 가져오기 / 내보내기: export / import
# ---------------------------------------------------------------
@handle_errors
@log_command
@timed
def cmd_export(args: argparse.Namespace) -> int:
    """export 명령: 조건에 맞는 거래를 CSV 파일로 저장해요."""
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

    if args.month:
        date_from, date_to = f"{args.month}-01", f"{args.month}-31"
    else:
        date_from, date_to = args.date_from, args.date_to
    check_date_range(date_from, date_to)

    repo = TransactionRepository(args.data_dir)
    matches = filter_transactions(repo.iter_all(), date_from=date_from, date_to=date_to)
    count = export_transactions(args.out, matches)

    print(f"✅ {count}건을 '{args.out}' 파일로 내보냈어요.")
    if count == 0:
        print("(조건에 맞는 거래가 없어서 헤더만 저장됐어요.)")
    return 0


@handle_errors
@log_command
@timed
def cmd_import(args: argparse.Namespace) -> int:
    """import 명령: CSV 파일의 거래를 한꺼번에 등록해요.
    잘못된 줄이 하나라도 있으면 아무것도 저장하지 않아요. (데이터 보호)"""
    repo = TransactionRepository(args.data_dir)
    known = set(CategoryStore(args.data_dir).list_all())

    # 1차: 전부 검사만 해요. (저장 안 함)
    problems: list[str] = []
    valid = 0
    for line_no, row in read_csv_rows(args.source):
        try:
            convert_csv_row(row, known)
            valid += 1
        except ValueError as error:
            problems.append(f"  - {line_no}번째 줄: {error}")

    if problems:
        shown = "\n".join(problems[:5])
        extra = f"\n  ...외 {len(problems) - 5}개" if len(problems) > 5 else ""
        raise BudgetError(
            f"CSV에 올바르지 않은 줄이 {len(problems)}개 있어서 아무것도 가져오지 않았어요.\n{shown}{extra}",
            "CSV 파일을 고친 뒤 다시 실행해 주세요. (없는 카테고리는 'category add 이름'으로 먼저 등록할 수 있어요)",
        )
    if valid == 0:
        raise BudgetError(
            "가져올 거래가 없어요. (헤더만 있는 파일이에요)",
            "헤더 아래에 거래 줄을 추가해 주세요.",
        )

    # 2차: 검사를 통과했으니 저장해요.
    def build() -> Any:
        for next_id, (_, row) in enumerate(read_csv_rows(args.source), start=repo.next_id()):
            yield Transaction(id=next_id, **convert_csv_row(row, known))

    count = repo.add_many(build())
    print(f"✅ {count}건을 가져왔어요.")
    return 0


# ---------------------------------------------------------------
# 명령어 해석기 만들기
# ---------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    """명령어 해석기를 만들어요."""
    parser = argparse.ArgumentParser(
        prog="python -m budget_app",
        description="나만의 용돈 기입장 프로그램",
        add_help=False,
    )
    parser.add_argument("-help", action="help", help="도움말을 보여줘요")
    subparsers = parser.add_subparsers(
        dest="command", required=True, title="명령어", metavar="<command>"
    )

    # 모든 명령이 함께 쓰는 옵션
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-help", action="help", help="도움말을 보여줘요")
    common.add_argument(
        "-data-dir", dest="data_dir", default="data",
        help="데이터를 저장할 폴더 (기본값: data)",
    )

    # add
    add_parser = subparsers.add_parser(
        "add", parents=[common], add_help=False,
        help="거래 추가하기", description="질문에 답해서 수입/지출 거래를 추가해요.",
    )
    add_parser.set_defaults(func=cmd_add)

    # list
    list_parser = subparsers.add_parser(
        "list", parents=[common], add_help=False,
        help="거래 목록 보기 (최신순)", description="최근 거래를 최신순으로 보여줘요.",
    )
    list_parser.add_argument(
        "-limit", type=positive_int, default=10,
        help="보여줄 개수 (기본값: 10)",
    )
    list_parser.set_defaults(func=cmd_list)

    # search
    search_parser = subparsers.add_parser(
        "search", parents=[common], add_help=False,
        help="조건으로 거래 검색하기",
        description="조건에 맞는 거래를 최신순으로 보여줘요. 조건을 여러 개 쓰면 모두 만족하는 거래만 나와요.",
    )
    search_parser.add_argument(
        "-from", dest="date_from", type=date_arg, metavar="YYYY-MM-DD",
        help="이 날짜부터 (그 날 포함)",
    )
    search_parser.add_argument(
        "-to", dest="date_to", type=date_arg, metavar="YYYY-MM-DD",
        help="이 날짜까지 (그 날 포함)",
    )
    search_parser.add_argument("-category", help="카테고리 (예: food)")
    search_parser.add_argument(
        "-type", choices=["income", "expense"], help="income(수입) 또는 expense(지출)"
    )
    search_parser.add_argument("-q", help="메모에 들어 있는 검색어 (대소문자 구분 없음)")
    search_parser.add_argument("-tag", help="태그 이름 (예: daily)")
    search_parser.add_argument(
        "-limit", type=positive_int, default=None,
        help="보여줄 최대 개수 (생략하면 전부)",
    )
    search_parser.set_defaults(func=cmd_search)

    # update (옵션 방식)
    update_parser = subparsers.add_parser(
        "update", parents=[common], add_help=False,
        help="거래 수정하기 (옵션 방식)",
        description="-id 로 거래를 고르고, 바꾸고 싶은 항목만 옵션으로 적어요.",
    )
    update_parser.add_argument(
        "-id", dest="transaction_id", type=positive_int, required=True, metavar="ID",
        help="수정할 거래의 id",
    )
    update_parser.add_argument("-date", type=date_arg, metavar="YYYY-MM-DD", help="새 날짜")
    update_parser.add_argument(
        "-type", choices=["income", "expense"], help="새 타입 (income 또는 expense)"
    )
    update_parser.add_argument("-category", help="새 카테고리 (등록된 것만 가능)")
    update_parser.add_argument("-amount", type=amount_arg, metavar="금액", help="새 금액 (양수)")
    update_parser.add_argument("-memo", help="새 메모 (비우려면 -memo \"\")")
    update_parser.add_argument(
        "-tags", type=parse_tags, help="새 태그 (쉼표로 구분, 비우려면 -tags \"\")"
    )
    update_parser.set_defaults(func=cmd_update)

    # delete
    delete_parser = subparsers.add_parser(
        "delete", parents=[common], add_help=False,
        help="거래 삭제하기", description="-id 로 거래 1건을 삭제해요.",
    )
    delete_parser.add_argument(
        "-id", dest="transaction_id", type=positive_int, required=True, metavar="ID",
        help="삭제할 거래의 id",
    )
    delete_parser.set_defaults(func=cmd_delete)

    # summary
    summary_parser = subparsers.add_parser(
        "summary", parents=[common], add_help=False,
        help="월별 요약 보기",
        description="한 달의 총수입/총지출/잔액, 예산 사용률, 카테고리별 지출 TOP N을 보여줘요.",
    )
    summary_parser.add_argument(
        "-month", type=month_arg, required=True, metavar="YYYY-MM",
        help="요약할 달 (예: 2026-12)",
    )
    summary_parser.add_argument(
        "-top", type=positive_int, default=3,
        help="보여줄 지출 카테고리 개수 (기본값: 3)",
    )
    summary_parser.set_defaults(func=cmd_summary)

    # budget set / show
    budget_parser = subparsers.add_parser(
        "budget", add_help=False,
        help="월 예산 설정/조회",
        description="월 예산을 저장(set)하거나 확인(show)해요.",
    )
    budget_parser.add_argument("-help", action="help", help="도움말을 보여줘요")
    budget_subparsers = budget_parser.add_subparsers(
        dest="budget_command", required=True, title="예산 명령어", metavar="<set|show>"
    )

    budget_set_parser = budget_subparsers.add_parser(
        "set", parents=[common], add_help=False,
        help="월 예산 저장하기", description="그 달의 예산을 저장해요. 이미 있으면 바꿔요.",
    )
    budget_set_parser.add_argument(
        "-month", type=month_arg, required=True, metavar="YYYY-MM",
        help="예산을 정할 달 (예: 2026-12)",
    )
    budget_set_parser.add_argument(
        "-amount", type=amount_arg, required=True, metavar="금액",
        help="예산 금액 (양수 정수, 예: 300000)",
    )
    budget_set_parser.set_defaults(func=cmd_budget_set)

    budget_show_parser = budget_subparsers.add_parser(
        "show", parents=[common], add_help=False,
        help="저장된 예산 보기", description="저장된 예산을 보여줘요. -month를 생략하면 전체를 보여줘요.",
    )
    budget_show_parser.add_argument(
        "-month", type=month_arg, default=None, metavar="YYYY-MM",
        help="확인할 달 (생략하면 전체)",
    )
    budget_show_parser.set_defaults(func=cmd_budget_show)

    # category add / list / remove
    category_parser = subparsers.add_parser(
        "category", add_help=False,
        help="카테고리 관리",
        description="카테고리를 추가(add), 조회(list), 삭제(remove)해요.",
    )
    category_parser.add_argument("-help", action="help", help="도움말을 보여줘요")
    category_subparsers = category_parser.add_subparsers(
        dest="category_command", required=True, title="카테고리 명령어",
        metavar="<add|list|remove>",
    )

    category_add_parser = category_subparsers.add_parser(
        "add", parents=[common], add_help=False,
        help="카테고리 추가", description="새 카테고리를 등록해요.",
    )
    category_add_parser.add_argument("name", help="추가할 카테고리 이름 (예: study)")
    category_add_parser.set_defaults(func=cmd_category_add)

    category_list_parser = category_subparsers.add_parser(
        "list", parents=[common], add_help=False,
        help="카테고리 목록", description="카테고리와 사용 건수를 보여줘요.",
    )
    category_list_parser.set_defaults(func=cmd_category_list)

    category_remove_parser = category_subparsers.add_parser(
        "remove", parents=[common], add_help=False,
        help="카테고리 삭제",
        description="카테고리를 삭제해요. 쓰는 거래가 있으면 -replace-with 로 대체 카테고리를 알려줘야 해요.",
    )
    category_remove_parser.add_argument("name", help="삭제할 카테고리 이름")
    category_remove_parser.add_argument(
        "-replace-with", dest="replace_with", default=None, metavar="CATEGORY",
        help="이 카테고리를 쓰던 거래를 옮길 카테고리",
    )
    category_remove_parser.set_defaults(func=cmd_category_remove)

    # export
    export_parser = subparsers.add_parser(
        "export", parents=[common], add_help=False,
        help="거래를 CSV로 내보내기",
        description="기간 조건(-month 또는 -from/-to)에 맞는 거래를 CSV 파일로 저장해요.",
    )
    export_parser.add_argument(
        "-out", required=True, metavar="FILE.csv", help="저장할 CSV 파일 이름"
    )
    export_parser.add_argument(
        "-month", type=month_arg, default=None, metavar="YYYY-MM", help="내보낼 달"
    )
    export_parser.add_argument(
        "-from", dest="date_from", type=date_arg, default=None, metavar="YYYY-MM-DD",
        help="이 날짜부터 (그 날 포함)",
    )
    export_parser.add_argument(
        "-to", dest="date_to", type=date_arg, default=None, metavar="YYYY-MM-DD",
        help="이 날짜까지 (그 날 포함)",
    )
    export_parser.set_defaults(func=cmd_export)

    # import
    import_parser = subparsers.add_parser(
        "import", parents=[common], add_help=False,
        help="CSV에서 거래 가져오기",
        description="CSV 파일(헤더: date,type,category,amount,memo,tags)의 거래를 한꺼번에 등록해요.",
    )
    import_parser.add_argument(
        "-from", dest="source", required=True, metavar="FILE.csv",
        help="가져올 CSV 파일 이름",
    )
    import_parser.set_defaults(func=cmd_import)
    return parser


def main(argv: list[str] | None = None) -> int:
    """프로그램의 시작점이에요. 종료 코드(0=정상)를 돌려줘요."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)