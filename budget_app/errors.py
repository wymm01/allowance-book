"""errors.py - 우리 프로그램만의 오류 종류를 정의하는 파일"""


class BudgetError(Exception):
    """사용자에게 '원인 + 해결 힌트'를 보여줄 때 쓰는 오류예요."""

    def __init__(self, cause: str, hint: str = "") -> None:
        super().__init__(cause)
        self.cause = cause  # 왜 안 됐는지
        self.hint = hint    # 어떻게 하면 되는지