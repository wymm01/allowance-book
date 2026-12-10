# 나만의 용돈 기입장 (Budget App)

파이썬 표준 라이브러리만 사용한 **콘솔 가계부 프로그램**입니다.
수입/지출 기록, 수정/삭제, 검색, 월별 요약, 카테고리 관리, 예산 초과 경고, CSV 가져오기/내보내기까지 지원합니다.
데이터는 JSONL 파일 3개에 영구 저장되며, 프로그램을 종료해도 유지됩니다.

## 개발 환경

- Python 3.10 이상
- 외부 라이브러리 없음 (표준 라이브러리만 사용, `pip install` 불필요)
- 옵션 표기는 `-`로 통일 (예: `-help`, `-limit`, `-month`)

## 실행 방법

프로젝트 폴더(`allowance-book`) 안에서 실행합니다.

```
python -m budget_app <command> [options]
```

모든 명령은 `-help`로 사용법을 볼 수 있습니다.

```
python -m budget_app -help
python -m budget_app search -help
```

저장 폴더는 기본값이 `./data`이며, `-data-dir 폴더이름` 옵션으로 바꿀 수 있습니다.

```
python -m budget_app list -data-dir my_data
```

## 폴더 구조

```
allowance-book/
├── README.md
├── budget_app/
│   ├── __init__.py      # 패키지 표시
│   ├── __main__.py      # python -m budget_app 시작점
│   ├── cli.py           # CLI: 명령어 해석, 입력/출력 화면
│   ├── services.py      # 서비스: 검색, 월별 요약 등 계산 로직
│   ├── storage.py       # 저장소: 파일 읽기/쓰기 (거래/카테고리/예산)
│   ├── models.py        # 모델: Transaction 데이터 구조
│   ├── validators.py    # 입력값 검사 (날짜, 타입, 금액, 태그)
│   ├── csv_io.py        # CSV 가져오기/내보내기
│   ├── decorators.py    # 공통 기능 데코레이터
│   └── errors.py        # 사용자용 오류(원인 + 해결 힌트)
└── data/                # 실행하면 자동으로 생성되는 저장 폴더
```

각 계층의 책임은 다음과 같습니다.

| 계층 | 파일 | 책임 |
|---|---|---|
| 모델 | `models.py` | 거래 1건의 데이터 구조(`Transaction`, dataclass) |
| 저장소 | `storage.py` | 파일 읽기/쓰기만 담당 (`TransactionRepository`, `CategoryStore`, `BudgetStore`) |
| 서비스 | `services.py` | 필터링, 검색, 월별 요약 같은 계산 |
| CLI | `cli.py` | 명령어 해석과 화면 출력 |

## 저장 파일 위치와 형식

저장 형식은 **JSONL**(한 줄에 데이터 1건)입니다. 기본 위치는 `./data/` 입니다.

| 파일 | 내용 | 한 줄 예시 |
|---|---|---|
| `data/transactions.jsonl` | 거래 내역 | `{"id": 1, "type": "expense", "date": "2026-12-10", "amount": 5000, "category": "food", "memo": "떡볶이", "tags": ["snack"]}` |
| `data/categories.jsonl` | 카테고리 목록 | `{"name": "food"}` |
| `data/budgets.jsonl` | 월별 예산 | `{"month": "2026-12", "amount": 300000}` |
| `data/app.log` | 명령 실행 로그 | `2026-12-11 05:04:37 cmd_list exit=0 0.002s` |

- 파일이나 폴더가 없으면 **자동으로 생성**합니다.
- 카테고리 파일이 없거나 비어 있으면 기본 카테고리 `food`, `transport`, `rent`, `etc`를 자동으로 만듭니다.
- 거래 필드: `id`(고유 번호), `type`(income/expense), `date`(YYYY-MM-DD), `amount`(양수 정수), `category`, `memo`(선택), `tags`(선택)

## 주요 명령 예시

| 명령 | 설명 | 예시 |
|---|---|---|
| `add` | 거래 추가 (대화형 입력) | `python -m budget_app add` |
| `list` | 최신순 목록 | `python -m budget_app list -limit 5` |
| `search` | 조건 검색 | `python -m budget_app search -category food -from 2026-12-01 -q 떡볶이` |
| `update` | 거래 수정 (**옵션 방식**) | `python -m budget_app update -id 3 -amount 7000 -memo "수정"` |
| `delete` | 거래 삭제 | `python -m budget_app delete -id 3` |
| `summary` | 월별 요약 | `python -m budget_app summary -month 2026-12 -top 3` |
| `budget set` | 월 예산 저장 | `python -m budget_app budget set -month 2026-12 -amount 300000` |
| `budget show` | 예산 조회 | `python -m budget_app budget show -month 2026-12` |
| `category add/list/remove` | 카테고리 관리 | `python -m budget_app category add study` |
| `export` | CSV 내보내기 | `python -m budget_app export -month 2026-12 -out export.csv` |
| `import` | CSV 가져오기 | `python -m budget_app import -from sample.csv` |

### add (거래 추가)

날짜, 타입, 카테고리, 금액, 메모, 태그를 순서대로 입력합니다. 잘못된 값(날짜 형식 오류, 0 이하 금액, 허용되지 않은 타입)은 **오류 안내 후 다시 입력**받습니다. 등록되지 않은 카테고리를 입력하면 새로 등록할지 물어봅니다. 저장되면 생성된 거래 id를 보여줍니다.

### list (목록)

최신순(날짜가 최근인 것부터, 같은 날이면 id가 큰 것부터)으로 출력합니다. `-limit N`으로 개수를 정하며 기본값은 10입니다.

### search (검색)

| 옵션 | 설명 |
|---|---|
| `-from`, `-to` | 기간 (YYYY-MM-DD, 그 날 포함) |
| `-category` | 카테고리 |
| `-type` | income 또는 expense |
| `-q` | 메모에 포함된 검색어 (대소문자 구분 없음) |
| `-tag` | 태그 |
| `-limit` | 최대 개수 (생략하면 전부) |

조건을 여러 개 쓰면 **모두 만족하는** 거래만 최신순으로 출력합니다.

### update (수정) - 옵션 방식으로 고정

`-id`로 거래를 고르고, 바꾸고 싶은 항목만 옵션으로 적습니다. (`-date`, `-type`, `-category`, `-amount`, `-memo`, `-tags`) 없는 id는 오류 메시지로 안내합니다.

### delete (삭제)

`delete -id N`으로 삭제합니다. 없는 id는 "찾을 수 없어요" 메시지를 보여줍니다.

### summary (월별 요약)

총수입, 총지출, 잔액(총수입 - 총지출), **카테고리별 지출 TOP N**(`-top`, 기본 3)을 보여줍니다. 그 달 예산이 설정되어 있으면 **예산 사용률(%)**과 **초과 경고**도 함께 출력합니다. 거래가 없는 달은 "데이터 없음"을 출력합니다.

### budget (예산)

`budget set`으로 월 예산을 저장하면 `data/budgets.jsonl`에 영구 저장됩니다. 같은 달을 다시 설정하면 새 금액으로 바뀝니다.

### category (카테고리)

- `category add 이름`: 추가 (이름은 앞뒤 공백 제거 + 소문자로 통일)
- `category list`: 목록과 카테고리별 거래 건수
- `category remove 이름`: 삭제. 해당 카테고리를 쓰는 거래가 있으면 **삭제를 막고**, `-replace-with 대체카테고리`를 함께 주면 거래를 그 카테고리로 옮긴 뒤 삭제합니다.

```
python -m budget_app category remove study -replace-with etc
```

### export / import (CSV)

- `export`는 `-month YYYY-MM` 또는 `-from`/`-to` 중 **하나 이상의 기간 조건이 필수**입니다. 처리 건수를 출력합니다.
- `import`는 CSV 전체를 먼저 검사하고, **잘못된 줄이 하나라도 있으면 아무것도 저장하지 않습니다.** (데이터 보호) 문제가 있는 줄 번호와 이유를 보여줍니다.

## import/export CSV 스키마

UTF-8, 헤더 포함, 열 순서는 아래와 같습니다.

| column | required | 설명 |
|---|---|---|
| date | Y | YYYY-MM-DD |
| type | Y | income / expense |
| category | Y | 등록된 카테고리 |
| amount | Y | 양수 정수 |
| memo | N | 문자열 |
| tags | N | 쉼표(,) 구분 문자열 (여러 개면 큰따옴표로 감싸기) |

```
date,type,category,amount,memo,tags
2026-11-03,expense,food,8000,점심,"lunch,daily"
2026-11-10,income,etc,50000,용돈,
2026-11-15,expense,transport,1500,지하철,
```

## 설계 설명

### 제너레이터 스트리밍

저장 파일을 한 번에 모두 읽지 않고 `yield`로 **한 줄씩** 처리합니다. `TransactionRepository.iter_all()`이 거래를 하나씩 내보내고, `filter_transactions()`가 조건에 맞는 것만 걸러서 내보냅니다. `list`는 `heapq.nlargest`로 최신 N개만 기억하므로, 거래가 아주 많아도 메모리를 적게 씁니다. `summary`도 거래를 모아두지 않고 합계만 더하며, CSV `import`/`export`도 한 줄씩 처리합니다.

### 데코레이터

공통 기능을 명령 함수에서 분리했습니다. (`decorators.py`)

| 데코레이터 | 하는 일 |
|---|---|
| `@handle_errors` | 오류가 나도 스택트레이스 대신 **원인 + 해결 힌트**를 출력하고 종료 코드 1로 종료 |
| `@log_command` | 실행한 명령, 종료 상태, 걸린 시간을 `data/app.log`에 기록 |
| `@timed` | 조회성 명령(list, search, summary, export, import)의 실행 시간을 출력 |

### 타입 힌트

모든 함수의 입력/출력에 타입 힌트를 적용했습니다. (예: `def parse_amount(text: str) -> int`, `def get(self, month: str) -> int | None`) 함수가 어떤 값을 받고 돌려주는지 코드만 봐도 알 수 있고, 편집기가 잘못된 사용을 미리 알려줍니다.

### 저장 안정성 (원자적 교체)

수정/삭제/카테고리 변경처럼 파일 전체를 다시 쓸 때는 **임시 파일(`.tmp`)에 먼저 전부 쓴 뒤 `os.replace`로 교체**합니다. 쓰는 도중에 프로그램이 멈춰도 원래 파일이 망가지지 않습니다.

## 오류 처리와 종료 코드

- 오류는 스택트레이스를 보여주지 않고 `⚠ 원인`과 `💡 해결 힌트`로 출력합니다.
- 종료 코드

| 코드 | 의미 |
|---|---|
| 0 | 정상 종료 |
| 1 | 실행 중 오류 (없는 id, 잘못된 CSV, 없는 카테고리 등) |
| 2 | 명령어/옵션 입력 오류 (필수 옵션 누락, 잘못된 날짜 형식 등) |

## 스크린샷

(아래 이미지는 `screenshots` 폴더에 있습니다.)

| 기능 | 화면 |
|---|---|
| 전체 명령어 | ![help](screenshots/14_final_help.png) |
| 목록 | ![list](screenshots/07_list_command.png) |
| 검색 | ![search](screenshots/08_search_command.png) |
| 월별 요약 | ![summary](screenshots/09_summary_command.png) |
| 예산 | ![budget 1](screenshots/10_budget_command_1.png) ![budget 2](screenshots/10_budget_command_2.png) |
| 카테고리 | ![category](screenshots/11_category.png) |
| 수정/삭제 | ![update-delete](screenshots/12_update_delete.png) |
| 가져오기/내보내기 | ![export-import](screenshots/13_export_import.png) |
| 실행 로그 | ![log](screenshots/14_decorators_log.png) |