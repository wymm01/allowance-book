# 나만의 용돈 기입장 (Budget App)

파이썬 표준 라이브러리만 사용한 **콘솔 가계부 프로그램**입니다.
수입/지출 기록, 수정/삭제, 검색, 월별 요약, 카테고리 관리, 예산 초과 경고, CSV 가져오기/내보내기까지 지원합니다.
데이터는 JSONL 파일 3개에 영구 저장되며, 프로그램을 종료해도 유지됩니다.

## 개발 환경

- Python 3.10 이상
- 외부 라이브러리 없음 (표준 라이브러리만 사용, `pip install` 불필요)
- 옵션 표기는 `-`로 통일 (예: `-help`, `-limit`, `-month`)

## 빠른 시작 (1분 데모)

받는 사람의 컴퓨터에 **Python 3.10 이상**과 **Git**만 있으면 됩니다. (`pip install` 불필요)

### 1) 받아서 실행하기

```
git clone https://github.com/wymm01/allowance-book.git
cd allowance-book
python -m budget_app -help
```

명령어 10개(`add`, `list`, `search`, `update`, `delete`, `summary`, `budget`, `category`, `export`, `import`)가 보이면 준비 끝입니다.

### 2) 데모 따라 하기

예시 데이터 `demo.csv`(12월 거래 6건)로 전체 흐름을 체험합니다. `-data-dir demo_data`를 붙이면 **별도 폴더**에 저장되어 내 진짜 데이터와 섞이지 않습니다.

| 순서 | 명령 | 기대하는 결과 |
|---|---|---|
| 1 | `python -m budget_app import -from demo.csv -data-dir demo_data` | `✅ 6건을 가져왔어요.` |
| 2 | `python -m budget_app list -data-dir demo_data` | 거래 6건이 최신순으로 출력 |
| 3 | `python -m budget_app budget set -month 2026-12 -amount 250000 -data-dir demo_data` | `✅ 2026-12 예산을 250,000원으로 저장했어요.` |
| 4 | `python -m budget_app summary -month 2026-12 -data-dir demo_data` | 총지출 267,000원, 사용률 106.8%, **예산 초과 경고** |
| 5 | `python -m budget_app search -category food -data-dir demo_data` | food 거래 2건 |
| 6 | `python -m budget_app update -id 2 -amount 9000 -memo "점심(수정)" -data-dir demo_data` | 2번 거래가 수정됨 |
| 7 | `python -m budget_app delete -id 6 -data-dir demo_data` | `✅ id 6번 거래를 삭제했어요.` (월세 삭제) |
| 8 | `python -m budget_app summary -month 2026-12 -data-dir demo_data` | 총지출 67,500원, 사용률 27.0%, **경고가 사라지고 남은 예산 표시** |
| 9 | `python -m budget_app search -from 2026-12-31 -to 2026-12-01 -data-dir demo_data` | `⚠ 원인` + `💡 해결 힌트` 출력 (종료 코드 1) |
| 10 | `python -m budget_app export -month 2026-12 -out demo_export.csv -data-dir demo_data` | `✅ 5건을 'demo_export.csv' 파일로 내보냈어요.` |

4번 결과 예시입니다.

```
=== 2026-12 월별 요약 (거래 6건) ===
총 수입 :      300,000원
총 지출 :      267,000원
잔액    :       33,000원

예산    :      250,000원
사용률  :       106.8%
⚠ 경고: 예산을 17,000원 초과했어요!

--- 카테고리별 지출 TOP 3 ---
1. rent            200,000원  (74.9%)
2. etc              45,000원  (16.9%)
3. food             20,500원  (7.7%)
```

거래를 직접 입력해 보려면 `python -m budget_app add -data-dir demo_data`를 실행하고 질문에 답하면 됩니다. 데모가 끝나면 `demo_data` 폴더와 `demo_export.csv` 파일을 지우면 됩니다.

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
├── benchmark.py         # 거래 10만 건 성능 측정 도구 (임시 폴더에서만 실험)
├── demo.csv             # 빠른 시작 데모용 예시 거래 6건
├── budget_app/
│   ├── __init__.py      # 패키지 표시
│   ├── __main__.py      # python -m budget_app 시작점
│   ├── cli.py           # CLI: 명령어 해석, 입력/출력 화면
│   ├── services.py      # 서비스: 검색, 월별 요약 등 계산 로직
│   ├── storage.py       # 저장소: 파일 읽기/쓰기, 백업, 잠금 (거래/카테고리/예산)
│   ├── models.py        # 모델: Transaction 데이터 구조
│   ├── validators.py    # 입력 검증: 값 검사(날짜/타입/금액/태그) + 명령 검사(기간 순서 등)
│   ├── csv_io.py        # CSV 가져오기/내보내기
│   ├── decorators.py    # 공통 기능 데코레이터 (오류 처리/입력 검증/로그/시간 측정)
│   └── errors.py        # 사용자용 오류(원인 + 해결 힌트)
└── data/                # 실행하면 자동으로 생성되는 저장 폴더
```

각 계층의 책임은 다음과 같습니다.

| 계층 | 파일 | 책임 |
|---|---|---|
| 모델 | `models.py` | 거래 1건의 데이터 구조(`Transaction`, dataclass). 어떤 항목이 있고 각각 어떤 타입인지만 정의합니다. |
| 저장소 | `storage.py` | 파일 읽기/쓰기만 담당 (`TransactionRepository`, `CategoryStore`, `BudgetStore`). 계산은 하지 않습니다. |
| 서비스 | `services.py` | 필터링, 검색, 월별 요약 같은 계산. 파일을 직접 열지 않고 저장소가 내보내는 거래를 받아 처리합니다. |
| CLI | `cli.py` | 명령어 해석과 화면 출력. 계산이나 파일 처리는 서비스/저장소에 맡깁니다. |
| 검증 | `validators.py` | 입력값이 올바른지 검사 (값 1개 검사 + 명령 전체 검사) |
| 공통 기능 | `decorators.py` | 여러 명령에 똑같이 필요한 기능을 한 곳에 모아 `@`로 붙임 |
| CSV | `csv_io.py` | CSV 읽기/쓰기와 한 줄 검사 |

**클래스를 나눈 이유**: `TransactionRepository`, `CategoryStore`, `BudgetStore`는 각각 파일 1개만 책임집니다. 저장 방식(예: JSONL → CSV)을 바꾸고 싶으면 `storage.py`만 고치면 되고, 출력 모양을 바꾸고 싶으면 `cli.py`만 고치면 됩니다.

## 저장 파일 위치와 형식

저장 형식은 **JSONL**(한 줄에 데이터 1건)입니다. 기본 위치는 `./data/` 입니다.

| 파일 | 내용 | 한 줄 예시 |
|---|---|---|
| `data/transactions.jsonl` | 거래 내역 | `{"id": 1, "type": "expense", "date": "2026-12-10", "amount": 5000, "category": "food", "memo": "떡볶이", "tags": ["snack"]}` |
| `data/categories.jsonl` | 카테고리 목록 | `{"name": "food"}` |
| `data/budgets.jsonl` | 월별 예산 | `{"month": "2026-12", "amount": 300000}` |
| `data/app.log` | 명령 실행 로그 | `2026-12-11 05:04:37 cmd_list exit=0 0.002s` |

수정/삭제할 때 잠깐 생기는 보조 파일도 있습니다. (자세한 내용은 아래 "안전한 저장" 참고)

| 파일 | 역할 |
|---|---|
| `*.jsonl.bak` | 수정/삭제 직전 상태의 백업 1벌 |
| `*.jsonl.tmp` | 새 내용을 임시로 쓰는 파일 (교체가 끝나면 사라짐) |
| `.lock` | 동시에 파일을 고치지 못하게 하는 자물쇠 (작업이 끝나면 사라짐) |

### 파일은 언제 만들어지나요?

| 시점 | 동작 |
|---|---|
| 아무 명령이나 처음 실행할 때 | `data/` 폴더가 없으면 자동 생성 |
| 거래를 다루는 명령 (`add`, `list` 등) | `transactions.jsonl`이 없으면 빈 파일로 자동 생성 |
| 카테고리를 다루는 명령 | `categories.jsonl`이 없거나 비어 있으면 기본 카테고리 `food`, `transport`, `rent`, `etc`를 자동 생성 |
| 예산을 다루는 명령 (`summary`, `budget`) | `budgets.jsonl`이 없으면 빈 파일로 자동 생성 |

**확인 방법**: 아무 명령(예: `python -m budget_app list`)을 한 번 실행한 뒤 `ls data`(Windows PowerShell에서도 동작)를 입력하면 `transactions.jsonl`, `categories.jsonl`, `budgets.jsonl`이 보입니다. 프로그램을 껐다 켜도 `list`로 같은 거래가 조회되면 영구 저장이 되는 것입니다.

거래 필드: `id`(고유 번호), `type`(income/expense), `date`(YYYY-MM-DD), `amount`(양수 정수), `category`, `memo`(선택), `tags`(선택)

### 저장 포맷 선택: 왜 CSV가 아니라 JSONL인가요?

과제에서 JSONL 또는 CSV 중 하나를 고르게 되어 있어서 두 방식을 비교했습니다.

| 비교 항목 | JSONL (선택) | CSV |
|---|---|---|
| 한 줄에 담는 것 | 거래 1건 (항목 이름이 같이 저장됨) | 거래 1건 (값만 저장, 이름은 맨 위 헤더) |
| 리스트 값(태그 여러 개) | `["snack", "daily"]`로 그대로 저장 | 쉼표 문제가 생겨 `"a,b"` 같은 별도 규칙이 필요 |
| 항목 추가/변경 | 새 항목을 넣어도 옛 줄이 그대로 읽힘 (`data.get("memo", "")`) | 열이 바뀌면 모든 줄을 고쳐야 함 |
| 파일 끝에 덧붙이기 | 한 줄만 붙이면 끝 | 가능 |
| 한 줄씩 읽기(스트리밍) | 줄 1개가 완결된 데이터라 가장 단순 | 가능하지만 헤더 처리가 필요 |
| 엑셀로 열기 | 바로 열기 어려움 | 바로 열림 |
| 사람이 읽기 | 줄이 길어서 보기 불편 | 표 모양이라 보기 편함 |

**채택 이유**: 거래에는 태그처럼 값이 여러 개인 항목이 있고, 한 줄씩 읽는 제너레이터 스트리밍과 JSONL이 가장 잘 맞습니다. 대신 CSV의 장점(엑셀에서 열기)은 **`export`/`import` 명령에서 CSV를 지원**해서 보완했습니다.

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

```
=== 거래 추가 ===
날짜 (YYYY-MM-DD, 예: 2026-12-10): 2026-13-40
  ⚠ 날짜 형식이 올바르지 않아요. 예: 2026-12-10 (YYYY-MM-DD)
날짜 (YYYY-MM-DD, 예: 2026-12-10): 2026-12-10
...
✅ 저장했어요! 거래 id: 3
```

### list (목록)

최신순(날짜가 최근인 것부터, 같은 날이면 id가 큰 것부터)으로 출력합니다. `-limit N`으로 개수를 정하며 기본값은 10입니다.

```
=== 최근 거래 3건 (최신순) ===
[  1] 2026-12-10  expense food       -     5,000원  떡볶이  #snack #daily
[  2] 2026-12-05  expense transport  -    12,000원  버스
[  3] 2026-12-01  income  etc        +    30,000원  용돈
⏱ 실행 시간: 0.001초
```

### search (검색)

| 옵션 | 설명 |
|---|---|
| `-from`, `-to` | 기간 (YYYY-MM-DD, 그 날 포함). `-from`이 `-to`보다 늦으면 오류 |
| `-category` | 카테고리 |
| `-type` | income 또는 expense |
| `-q` | 메모에 포함된 검색어 (대소문자 구분 없음) |
| `-tag` | 태그 |
| `-limit` | 최대 개수 (생략하면 전부) |

조건을 여러 개 쓰면 **모두 만족하는** 거래만 최신순으로 출력합니다. 조건에 맞는 거래가 없으면 "조건에 맞는 거래가 없어요"를 출력합니다.

### update (수정) - 옵션 방식으로 고정

`-id`로 거래를 고르고, 바꾸고 싶은 항목만 옵션으로 적습니다. (`-date`, `-type`, `-category`, `-amount`, `-memo`, `-tags`) 바꿀 항목이 하나도 없거나 없는 id이면 오류 메시지로 안내합니다.

### delete (삭제)

`delete -id N`으로 삭제합니다. 없는 id는 "찾을 수 없어요" 메시지를 보여줍니다.

### summary (월별 요약)

총수입, 총지출, 잔액(총수입 - 총지출), **카테고리별 지출 TOP N**(`-top`, 기본 3)을 보여줍니다. 그 달 예산이 설정되어 있으면 **예산 사용률(%)**과 **초과 경고**도 함께 출력합니다. 거래가 없는 달은 "데이터 없음"을 출력합니다.

**예산이 있고 넘지 않았을 때**

```
=== 2026-12 월별 요약 (거래 3건) ===
총 수입 :       30,000원
총 지출 :       17,000원
잔액    :       13,000원

예산    :      100,000원
사용률  :        17.0%
남은 예산: 83,000원
```

**예산을 초과했을 때**

```
예산    :       10,000원
사용률  :       190.0%
⚠ 경고: 예산을 9,000원 초과했어요!
```

**예산이 없을 때**

```
예산: 설정 안 됨 (budget set -month YYYY-MM -amount 금액 으로 설정해 보세요)
```

**거래가 없는 달**

```
=== 2026-11 월별 요약 ===
데이터 없음: 이 달에는 거래 내역이 없어요.
```

### budget (예산)

`budget set`으로 월 예산을 저장하면 `data/budgets.jsonl`에 영구 저장됩니다. 같은 달을 다시 설정하면 새 금액으로 바뀝니다. `budget show -month YYYY-MM`으로 한 달, `budget show`로 전체 예산을 볼 수 있습니다.

### category (카테고리)

- `category add 이름`: 추가 (이름은 앞뒤 공백 제거 + 소문자로 통일)
- `category list`: 목록과 카테고리별 거래 건수
- `category remove 이름`: 삭제. 해당 카테고리를 쓰는 거래가 있으면 **삭제를 막고**, `-replace-with 대체카테고리`를 함께 주면 거래를 그 카테고리로 옮긴 뒤 삭제합니다.

```
python -m budget_app category remove study -replace-with etc
```

**데이터 일관성(무결성) 보장 방식**

| 상황 | 동작 |
|---|---|
| 쓰는 거래가 있는데 `-replace-with` 없이 삭제 | 삭제하지 않고 오류 + 해결 힌트 출력 |
| 대체 카테고리가 등록되어 있지 않음 | 아무것도 바꾸지 않고 오류 출력 |
| 삭제할 카테고리와 대체 카테고리가 같음 | 아무것도 바꾸지 않고 오류 출력 |
| 모든 조건 통과 | 거래의 카테고리를 먼저 모두 바꾼 뒤, 카테고리를 삭제 (거래가 없는 카테고리를 가리키는 일이 없음) |

검증하려면 삭제 후 `category list`로 거래 건수가 대체 카테고리로 옮겨졌는지 확인합니다.

### export / import (CSV)

- `export`는 `-month YYYY-MM` 또는 `-from`/`-to` 중 **하나 이상의 기간 조건이 필수**입니다. 처리 건수를 출력합니다.
- `import`는 CSV 전체를 먼저 검사하고, **잘못된 줄이 하나라도 있으면 아무것도 저장하지 않습니다.** (데이터 보호) 문제가 있는 줄 번호와 이유를 보여줍니다.

**import 실패 후 다시 가져오는 흐름**

```
$ python -m budget_app import -from bad.csv
⚠ CSV에 올바르지 않은 줄이 2개 있어서 아무것도 가져오지 않았어요.
  - 2번째 줄: 날짜 형식이 올바르지 않아요. 예: 2026-12-10 (YYYY-MM-DD)
  - 3번째 줄: 등록되지 않은 카테고리예요: '없는카테고리'
💡 해결 힌트: CSV 파일을 고친 뒤 다시 실행해 주세요. ...
```

1. 오류 메시지에 나온 **줄 번호**를 CSV에서 찾아 고칩니다. (엑셀이나 메모장 사용)
2. 없는 카테고리는 `python -m budget_app category add 이름`으로 먼저 등록해도 됩니다.
3. 같은 명령을 다시 실행합니다. 첫 시도에서 아무것도 저장되지 않았으므로 **중복 등록 걱정 없이** 다시 실행할 수 있습니다.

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

저장 파일을 한 번에 모두 읽지 않고 `yield`로 **한 줄씩** 처리합니다. 적용된 곳은 다음과 같습니다.

| 경로 | 흐름 |
|---|---|
| 거래 읽기 | `iter_all()`이 파일을 한 줄씩 읽어 거래를 하나씩 `yield` |
| 검색 | `filter_transactions()`가 `iter_all()`의 거래를 받아 조건에 맞는 것만 `yield` |
| list | `heapq.nlargest`가 흘러오는 거래 중 최신 N개만 기억 (거래가 아무리 많아도 메모리에는 N개) |
| summary | 거래를 모아두지 않고 합계 숫자만 더함 |
| 수정/삭제 | 거래를 하나씩 읽으며 임시 파일에 바로 씀 (전체를 메모리에 올리지 않음) |
| CSV export | 걸러진 거래를 한 줄씩 CSV에 씀 |
| CSV import | `read_csv_rows()`가 CSV를 한 줄씩 `yield`하고, 검사와 저장 모두 한 줄씩 처리 |

### 데코레이터

공통 기능을 명령 함수에서 분리했습니다. (`decorators.py`)

| 데코레이터 | 하는 일 |
|---|---|
| `@handle_errors` | 오류가 나도 스택트레이스 대신 **원인 + 해결 힌트**를 출력하고 종료 코드 1로 종료 |
| `@validate_args(검사함수...)` | 명령을 실행하기 **전에** 입력값을 검사. 하나라도 실패하면 명령은 실행되지 않음 |
| `@log_command` | 실행한 명령, 종료 상태, 걸린 시간을 `data/app.log`에 기록 |
| `@timed` | 조회성 명령(list, search, summary, export, import)의 실행 시간을 출력 |

입력 검증도 데코레이터로 분리했습니다. 검사 함수는 `validators.py`에 두고, 명령에는 `@validate_args(...)`만 붙입니다.

```python
@handle_errors
@log_command
@validate_args(check_date_order)      # 실행 전에 -from <= -to 인지 검사
@timed
def cmd_search(args): ...
```

| 검사 함수 | 붙은 명령 | 검사 내용 |
|---|---|---|
| `check_date_order` | `search` | `-from`이 `-to`보다 늦으면 오류 |
| `check_export_period` | `export` | 기간 조건이 없거나, `-month`와 `-from/-to`를 같이 쓰면 오류 |
| `check_update_has_changes` | `update` | 바꿀 항목이 하나도 없으면 오류 |

이렇게 하면 명령 함수 안에는 "진짜 일"만 남고, 검증 규칙은 한 곳에서 관리되며, 새 명령에도 `@validate_args`만 붙이면 같은 방식으로 검증할 수 있습니다.

### 타입 힌트

모든 함수의 입력/출력에 타입 힌트를 적용했습니다. 얻은 효과는 다음과 같습니다.

| 효과 | 예 |
|---|---|
| 읽기 쉬움 | `def parse_amount(text: str) -> int` : 글자를 받아 정수를 돌려준다는 것을 코드만 봐도 앎 |
| 빈 값 처리를 강제로 떠올리게 함 | `def get(self, month: str) -> int \| None` : 예산이 없으면 `None`이 올 수 있다는 약속. 그래서 `print_budget_status`에서 "예산: 설정 안 됨" 처리를 따로 만듦 |
| 오류 예방 | `amount: int`에 글자를 넣으면 편집기가 실행 전에 경고 |
| 자동완성 | `Transaction` 객체에서 `t.`을 입력하면 `date`, `amount` 등 필드가 자동완성 목록에 나옴 |

### 안전한 저장 (원자적 교체, 백업, 동시 실행 방지)

수정/삭제/카테고리 변경처럼 파일 전체를 다시 쓸 때의 순서입니다. (`write_lines_safely`)

1. **임시 파일(`.tmp`)에 새 내용을 먼저 전부 씁니다.** 이 단계에서 멈추거나 오류가 나도 원래 파일은 그대로이고, 임시 파일은 지워집니다.
2. **기존 파일을 `.bak`으로 백업**합니다. (직전 상태 1벌 유지)
3. `os.replace`로 **한 번에 교체**합니다.

**동시 실행 충돌 방지**: 명령 두 개가 동시에 같은 파일을 고치면 데이터가 꼬일 수 있어서, 파일을 바꾸는 작업은 `data/.lock` 자물쇠 파일을 잡은 상태에서만 합니다.

| 상황 | 동작 |
|---|---|
| 자물쇠가 비어 있음 | 자물쇠를 잡고 작업한 뒤 풀기 |
| 다른 작업이 자물쇠를 쥐고 있음 | 최대 5초까지 기다렸다가, 그래도 안 풀리면 오류 + 해결 힌트 출력 (종료 코드 1) |
| 60초보다 오래된 자물쇠 | 프로그램이 비정상 종료되며 남은 것으로 보고 자동으로 치움 |
| 거래 번호(id) 발급 | 자물쇠를 잡은 상태에서 "가장 큰 번호 + 1"로 정하므로, 동시에 `add`해도 번호가 겹치지 않음 |

**동시 실행 검증**: 25개의 `add`를 동시에 실행했을 때 저장된 거래 25건의 id가 모두 서로 다른 값(1~25)이었습니다.

**복구 방법** (데이터 파일이 깨졌을 때): 직전 상태의 백업으로 되돌립니다.

```
copy data\transactions.jsonl.bak data\transactions.jsonl      (Windows)
cp data/transactions.jsonl.bak data/transactions.jsonl        (Mac/Linux)
```

## 성능 분석 (거래 10만 건 기준)

### 1) 병목 지점 (어디가 느려지는가)

JSONL은 "한 줄씩 읽는" 구조라서, 거래가 n건이면 대부분의 작업이 파일 전체를 한 번 훑는 **O(n)** 입니다.

| 작업 | 왜 느려지는가 | 시간 복잡도 |
|---|---|---|
| `list`, `search`, `summary` | 조건에 맞는 것이 몇 건이든 파일 전체를 읽어야 함 | O(n) |
| `add`의 번호 계산 (`next_id`) | 가장 큰 id를 찾으려고 전체를 훑음 | O(n) |
| `update`/`delete`의 존재 확인 (`get`) | id를 찾으려고 전체를 훑음 | O(n) |
| `update`/`delete` 본 작업 | 1건만 바꿔도 **파일 전체를 다시 씀** (가장 큰 병목) | O(n) 읽기 + O(n) 쓰기 |
| `category list`/`remove` | 카테고리별 건수를 세려고 전체를 훑음 | O(n) |

### 2) 측정 결과

`python benchmark.py`로 임시 폴더에 가짜 거래 100,000건을 만들어 측정합니다. (내 진짜 data 폴더는 건드리지 않습니다.)

아래는 개발 환경(Linux, Python 3.12)에서 측정한 예시 값입니다. 컴퓨터마다 다릅니다.

| 작업 | 걸린 시간 |
|---|---|
| 데이터 생성 (10만 건 추가) | 약 0.7초 |
| `list -limit 10` | 약 0.26초 |
| `search -category food -q memo` | 약 0.25초 |
| `summary -month 2026-06` | 약 0.24초 |
| `next_id` (add할 때마다) | 약 0.24초 |
| `get(id)` (update/delete 전) | 약 0.23초 |
| `update` 1건 | 약 1.0초 |
| `delete` 1건 | 약 1.0초 |

**해석**: 조회 계열은 약 0.25초로 한 번 훑는 비용이고, `update`/`delete`는 확인(읽기) + 전체 다시 쓰기가 합쳐져 약 4배 느립니다. 메모리는 어느 경우에도 거래 전체가 아닌 한 줄(또는 최신 N건)만 사용합니다.

### 3) 개선안 (병목별로 분리)

| 병목 | 개선안 | 장점 | 단점 / 이유로 적용하지 않음 |
|---|---|---|---|
| `next_id`가 매번 전체를 훑음 | 마지막 id를 `data/meta.json` 같은 작은 파일에 저장해 두고 `+1` | O(n) → O(1) | 메타 파일과 거래 파일이 어긋날 위험 (복구 로직 필요) |
| `get(id)` 전체 훑기 | **색인(index) 파일**: `{id: 파일 안 위치(byte offset)}`을 저장하고, 위치로 바로 이동해 읽기 | 검색 O(n) → O(1) | 수정/삭제 때마다 색인도 다시 만들어야 함 |
| 월별 `summary`/`search -from -to` | 거래를 **월별 파일**(`transactions-2026-12.jsonl`)로 나눠 필요한 달만 읽기 | 읽는 양이 약 1/12로 감소 | 기간이 여러 달이면 여러 파일을 열어야 하고, id 관리가 복잡해짐 |
| `update`/`delete`가 전체를 다시 씀 | 삭제는 "삭제 표시"만 추가하고 나중에 한꺼번에 정리(compaction) | 쓰기 비용 대폭 감소 | 읽을 때마다 삭제 표시를 건너뛰어야 함 |
| 위 문제 전체 | 표준 라이브러리 `sqlite3`(데이터베이스)로 교체 | 색인, 트랜잭션, 동시성을 모두 해결 | 과제 조건이 "파일 기반 JSONL/CSV 저장"이라 채택하지 않음 |

이번 과제의 데이터 규모(개인 용돈 기입장, 수천 건 이하)에서는 조회가 0.01초 이내로 끝나므로 구현이 단순한 현재 방식을 선택했고, 규모가 커졌을 때의 한계와 순서(① 마지막 id 저장 → ② 월별 파일 분리 → ③ sqlite3 전환)를 위처럼 정리했습니다.

## 오류 처리와 종료 코드

- 오류는 스택트레이스를 보여주지 않고 `⚠ 원인`과 `💡 해결 힌트`로 출력합니다. (모든 오류가 같은 형식입니다.)
- 종료 코드

| 코드 | 의미 |
|---|---|
| 0 | 정상 종료 |
| 1 | 실행 중 오류 (없는 id, 잘못된 CSV, 없는 카테고리, 입력 검증 실패 등) |
| 2 | 명령어/옵션 입력 오류 (필수 옵션 누락, 잘못된 날짜 형식 등 - 파이썬이 자동으로 처리) |

**오류 출력 예시와 종료 코드 확인** (PowerShell에서는 `echo $LASTEXITCODE`, Mac/Linux에서는 `echo $?`)

```
$ python -m budget_app search -from 2026-12-31 -to 2026-12-01
⚠ -from 날짜가 -to 날짜보다 늦어요.
💡 해결 힌트: 두 날짜의 순서를 바꿔서 다시 입력해 보세요. 예: -from 2026-12-01 -to 2026-12-31
(종료 코드 1)

$ python -m budget_app update -id 999 -memo hi
⚠ id 999번 거래를 찾을 수 없어요.
💡 해결 힌트: 'python -m budget_app list'로 존재하는 id를 확인해 보세요.
(종료 코드 1)

$ python -m budget_app export -out x.csv
⚠ 내보낼 기간이 필요해요.
💡 해결 힌트: -month 2026-12 또는 -from 2026-12-01 -to 2026-12-31 처럼 기간을 알려주세요.
(종료 코드 1)

$ python -m budget_app summary
usage: python -m budget_app summary [-help] [-data-dir DATA_DIR] -month YYYY-MM [-top TOP]
python -m budget_app summary: error: the following arguments are required: -month
(종료 코드 2)
```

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