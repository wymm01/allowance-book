"""decorators.py - 여러 명령에 공통으로 붙이는 기능(데코레이터)을 모아둔 파일"""

import argparse
import functools
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Callable

from .errors import BudgetError

Command = Callable[[argparse.Namespace], int]
Check = Callable[[argparse.Namespace], None]


def handle_errors(func: Command) -> Command:
    """오류가 나도 어려운 오류 문구(스택트레이스) 대신 '원인 + 해결 힌트'를 보여줘요.
    정상은 0, 오류는 1로 끝나요."""

    @functools.wraps(func)
    def wrapper(args: argparse.Namespace) -> int:
        try:
            return func(args)
        except BudgetError as error:
            print(f"⚠ {error.cause}")
            if error.hint:
                print(f"💡 해결 힌트: {error.hint}")
            return 1
        except (KeyboardInterrupt, EOFError):
            print("\n입력을 취소했어요.")
            return 1
        except UnicodeDecodeError:
            print("⚠ 파일의 글자 인코딩을 읽을 수 없어요.")
            print("💡 해결 힌트: CSV 파일을 UTF-8 형식으로 다시 저장한 뒤 시도해 보세요.")
            return 1
        except (json.JSONDecodeError, KeyError, ValueError):
            print("⚠ 데이터 파일의 내용이 올바르지 않아요.")
            print("💡 해결 힌트: data 폴더의 .jsonl 파일에 깨진 줄이 없는지 확인해 보세요. (문제가 계속되면 .bak 백업 파일로 되돌릴 수 있어요)")
            return 1
        except PermissionError:
            print("⚠ 파일을 읽거나 쓸 권한이 없어요.")
            print("💡 해결 힌트: 다른 프로그램에서 파일을 열어두었다면 닫고, 저장 폴더 권한을 확인해 보세요.")
            return 1
        except OSError as error:
            print(f"⚠ 파일을 다루는 중 문제가 생겼어요. ({error.strerror or type(error).__name__})")
            print("💡 해결 힌트: 경로가 맞는지, 저장 공간이 충분한지 확인해 보세요.")
            return 1
        except Exception as error:
            print(f"⚠ 예상하지 못한 오류가 생겼어요. ({type(error).__name__})")
            print("💡 해결 힌트: 입력한 명령어를 다시 확인하고, 계속되면 data 폴더를 백업한 뒤 다시 시도해 보세요.")
            return 1

    return wrapper


def validate_args(*checks: Check) -> Callable[[Command], Command]:
    """명령을 실행하기 전에 입력값(옵션)을 먼저 검사해요. (입력 검증 데코레이터)
    검사 함수(validators.py)를 여러 개 끼울 수 있고, 하나라도 실패하면 명령은 실행되지 않아요.
    사용 예:  @validate_args(check_date_order)"""

    def decorator(func: Command) -> Command:
        @functools.wraps(func)
        def wrapper(args: argparse.Namespace) -> int:
            for check in checks:
                check(args)  # 문제가 있으면 BudgetError 가 발생해요.
            return func(args)

        return wrapper

    return decorator


def log_command(func: Command) -> Command:
    """명령이 실행될 때마다 data/app.log 에 한 줄씩 기록해요. (실행 로그)"""

    @functools.wraps(func)
    def wrapper(args: argparse.Namespace) -> int:
        start = time.perf_counter()
        status = "unknown"
        try:
            result = func(args)
            status = f"exit={result}"
            return result
        except BaseException as error:
            status = f"error={type(error).__name__}"
            raise
        finally:
            elapsed = time.perf_counter() - start
            try:
                log_dir = Path(args.data_dir)
                log_dir.mkdir(parents=True, exist_ok=True)
                with open(log_dir / "app.log", "a", encoding="utf-8") as f:
                    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    f.write(f"{now} {func.__name__} {status} {elapsed:.3f}s\n")
            except OSError:
                pass  # 로그를 못 남겨도 프로그램은 계속 돼요.

    return wrapper


def timed(func: Command) -> Command:
    """명령이 끝나면 걸린 시간을 보여줘요. (실행 시간 측정)"""

    @functools.wraps(func)
    def wrapper(args: argparse.Namespace) -> int:
        start = time.perf_counter()
        try:
            return func(args)
        finally:
            print(f"⏱ 실행 시간: {time.perf_counter() - start:.3f}초")

    return wrapper