# qa-web-guard

Python과 Playwright로 만드는 로컬 웹 품질 검증 도구입니다. 화면 동작뿐 아니라 로딩 시간, 콘솔 에러, HTTP 4xx/5xx까지 확인하고 결과를 리포트로 남기는 것을 목표로 합니다.

**[최근 테스트 결과 보기](https://min-des.github.io/qa-web-guard/)**

> **현재 상태:** Phase 1 완료. `main`에 push하면 계정별 스모크 테스트 4개가 자동으로 실행되고 결과 페이지가 갱신됩니다.

## 진행 현황

| 단계 | 내용 | 상태 |
|---|---|---|
| Phase 1 | SauceDemo 스모크 테스트, 로딩 시간 비교, 리포트, 결과 페이지 자동 게시 | 완료 |
| Phase 2 | 팝업, 동적 대기, Flaky 대응 (The Internet) | 예정 |
| Phase 3 | API 응답 검증 (Automation Exercise) | 예정 |
| Phase 4 | SQLite로 데이터 정합성 검증, 실행 간 추세 비교 | 예정 |
| Phase 5 | 문서 마감, 수작업 대비 실행 시간 비교 | 예정 |

### Phase 1 세부 단계

- [x] 개발 환경과 기본 설정
- [x] 테스트 대상 설정 (`config/targets.yaml`)
- [x] 케이스별 격리 (`page` 픽스처)
- [x] `standard_user` 로그인과 상품 목록 확인
- [x] 실패 증적 저장, 콘솔·HTTP 에러 수집
- [x] 나머지 계정 3종과 로딩 시간 검증
- [x] JSON 요약과 HTML 리포트
- [x] 결과 페이지와 GitHub Actions 설정 파일 작성
- [x] GitHub에서 자동 실행과 Pages 게시 확인

## 진행 기록

오래된 순서대로 적습니다.

### 1. 개발 환경과 기본 설정 (2026-12-30)

- `requirements.txt`: 직접 쓰는 패키지 5개의 버전을 고정했습니다. 어느 PC에서나 같은 환경을 만들기 위해서입니다.
- `pytest.ini`: 마커 `smoke`, `regression`, `flaky_check`를 등록했습니다. `--strict-markers`를 켜서 마커 이름의 오타를 에러로 잡습니다.
- `.gitignore`: 가상환경, 실행 결과물, `.env`를 Git에서 제외했습니다.

### 2. 테스트 대상 설정 (2026-12-30)

`config/targets.yaml`에 SauceDemo의 URL, 화면 크기, 시간 기준, 계정을 모았습니다. 값이 바뀌어도 테스트 코드를 고치지 않기 위해서입니다.

**시간 기준을 둘로 나눈 이유:** "느리지만 열림"과 "아예 안 열림"을 구분하기 위해서입니다.

| 설정 | 값 | 의미 |
|---|---|---|
| `max_ms` | 3초 | 로그인 클릭부터 상품 목록 표시까지 걸린 시간이 이를 넘으면 "느림"으로 판정 |
| `timeout_ms` | 10초 | 이 시간 안에 요소가 나타나지 않으면 테스트 실패 |

**계정별 기대 결과:** 의도적으로 결함을 넣은 계정은 그 결함을 탐지해야 통과입니다.

| 계정 | 기대 결과 |
|---|---|
| `standard_user` | 정상 로그인 (비교 기준) |
| `locked_out_user` | 로그인 차단과 안내 문구 표시 |
| `problem_user` | 모든 상품에 같은 이미지가 나오는 결함 탐지 |
| `performance_glitch_user` | 로딩 지연 탐지 |

### 3. 첫 스모크 테스트 (2026-12-30)

`standard_user`로 로그인하면 상품 목록과 첫 상품이 보이는지 확인합니다.

- `tests/conftest.py`: `targets.yaml`을 읽어 테스트에 전달하고, 브라우저 화면 크기를 적용합니다.
- `tests/test_smoke.py`: 로그인 테스트가 들어 있습니다.

**설계 근거**

- **격리:** `pytest-playwright`의 `page` 픽스처가 테스트마다 새 브라우저 컨텍스트를 엽니다. 이전 테스트의 쿠키나 로그인 상태가 섞이지 않습니다.
- **로케이터:** 테스트용 속성인 `data-test`를 씁니다. 디자인이나 문구가 바뀌어도 잘 깨지지 않습니다.
- **대기:** 고정 시간을 쉬지 않고 `expect(...).to_be_visible()`로 요소가 보일 때까지 기다립니다.

### 4. 에러 수집과 실패 증적 저장 (2026-12-30)

테스트가 실패하면 원인을 찾는 데 필요한 정보를 `artifacts/failures/<시각>_<테스트명>/`에 저장합니다.

| 파일 | 내용 |
|---|---|
| `evidence.json` | URL, 소요 시간, 에러 메시지, 콘솔 에러, JS 예외, HTTP 4xx/5xx 목록 |
| `screenshot.png` | 실패 시점의 전체 화면 |

- `runner/driver.py`: 브라우저 에러를 수집합니다.
- `runner/reporter.py`: 증적을 저장합니다.
- `tests/conftest.py`: 두 기능을 `page` 픽스처에 연결했습니다. 테스트 코드를 고치지 않아도 모든 테스트에 적용됩니다.

**설계 근거**

- **콘솔·HTTP 에러만으로는 실패시키지 않습니다.** SauceDemo는 로그인에 실패한 화면에서도 외부 로그 서비스(`backtrace.io`)가 401을 반환했습니다. 이런 외부 에러까지 실패로 보면 거짓 실패가 생기므로, 지금은 원인 분석용으로 기록만 합니다.
- **비밀번호는 저장하지 않습니다.** Playwright의 에러 메시지에 붙는 화면 스냅샷에는 입력한 비밀번호가 그대로 들어 있어, 그 부분을 잘라 내고 저장합니다. (6번에서 `***`로 가리는 방식으로 바꿨습니다)

**로드맵 변경:** 설치하지 않아도 결과를 볼 수 있도록 GitHub Actions와 GitHub Pages 게시를 Phase 1의 마지막 단계로 추가했습니다. 서버가 있는 별도 웹사이트는 QA 역량에 집중하기 위해 만들지 않습니다.

### 5. 계정별 검증과 로딩 시간 측정 (2026-12-30)

계정 4종의 테스트를 완성했습니다. 판정 기준은 실제 사이트의 동작을 먼저 확인한 뒤 정했습니다.

| 계정 | 통과 조건 | 실제로 확인한 동작 |
|---|---|---|
| `standard_user` | 3초 안에 상품이 보이고, 상품마다 이미지가 다름 | 약 0.1초, 이미지 6개가 모두 다름 |
| `locked_out_user` | 차단 문구가 나오고 상품 목록이 없음 | 로그인 화면에 차단 문구 표시 |
| `problem_user` | 모든 상품의 이미지가 같은 파일임 | 이미지 6개가 모두 `sl-404` 파일 |
| `performance_glitch_user` | 상품은 보이지만 3초를 넘김 | 약 5.1초 |

- `runner/checks.py`: 로그인, 시간 측정, 이미지 목록 확인 함수입니다. 합격 여부는 테스트 파일에서 판단합니다.
- `tests/test_smoke.py`: 3번에서 만든 로그인 테스트에 시간과 이미지 검증을 더하고, 나머지 계정 3종을 추가했습니다.

**설계 근거**

- **측정 구간:** 로그인 버튼을 누르기 직전부터 첫 상품이 보일 때까지입니다. 첫 화면을 여는 시간은 계정과 관계없어서 뺐습니다.
- **임계값 3초:** 정상 계정(약 0.1초)과 지연 계정(약 5.1초) 사이에 여유 있게 있어, 네트워크가 조금 느려져도 판정이 잘 뒤집히지 않습니다.
- **테스트 자체를 검증:** 계정을 서로 바꿔 넣으면 테스트 4개가 모두 실패하는 것을 확인했습니다. 항상 통과하기만 하는 테스트가 아닙니다.

### 6. JSON 요약과 HTML 리포트 (2026-12-30)

테스트를 실행할 때마다 `artifacts/`에 결과 파일 2개를 최신 내용으로 덮어씁니다.

| 파일 | 용도 | 내용 |
|---|---|---|
| `summary.json` | 프로그램이 읽는 요약 (결과 페이지의 데이터) | 통과·실패 수, 실행 시각, 계정별 로딩 시간, 증적 경로 |
| `report.html` | 사람이 읽는 상세 리포트 | 테스트별 결과와 에러 로그 |

- `runner/reporter.py`: 요약 저장과 비밀번호 가리기를 추가했습니다.
- `tests/conftest.py`: pytest 훅으로 테스트별 결과를 모아 마지막에 저장합니다.
- `tests/test_smoke.py`: `record_property`로 계정명과 로딩 시간을 남깁니다.

**설계 근거**

- **`failed`와 `error`를 구분합니다.** `failed`는 테스트 본문에서 난 실패, `error`는 준비나 정리 중에 난 실패입니다. 제품 문제인지 테스트 환경 문제인지 가려내는 첫 단서가 됩니다.
- **비밀번호를 `***`로 가립니다.** 4번에서는 화면 스냅샷만 잘라 냈는데, 비밀번호는 입력 동작이 실패한 로그에도 나올 수 있습니다. 그래서 값 자체를 찾아 가리도록 바꾸고, JSON과 HTML에 모두 적용했습니다.

### 7. 결과 페이지와 자동 실행 설정 (2026-12-30)

설치하지 않아도 링크로 결과를 볼 수 있도록 결과 페이지를 만들고, 자동 게시 설정을 작성했습니다.

```text
main에 push → GitHub Actions가 테스트 실행 → GitHub Pages에 결과 게시
```

- `runner/page.py`, `runner/page_template.html`: 테스트가 끝나면 `artifacts/index.html`을 만듭니다. 통과·실패 수, 마지막 실행 시각, 계정별 로딩 시간 그래프, 실패 화면 링크가 들어갑니다.
- `.github/workflows/test.yml`: 자동 실행과 게시 설정입니다.

**설계 근거**

- **서버 없는 정적 페이지:** 결과를 보여 주는 데는 HTML 파일 하나로 충분합니다. 관리할 서버가 없고, PC에서 더블클릭해도 열립니다.
- **실패해도 게시:** 결과를 가장 봐야 할 때는 테스트가 실패했을 때입니다. 그래서 실패한 결과도 그대로 게시합니다.
- **자동 재시도 없음:** 재시도로 통과시키면 간헐적 실패(Flaky)가 가려지므로 넣지 않았습니다.

**확인 결과:** GitHub Actions에서 테스트 4개가 모두 통과했고, 결과가 GitHub Pages에 게시됐습니다.

- **GitHub Pages:** `https://min-des.github.io/qa-web-guard`

## 설치 방법 (Windows PowerShell)

Python 3.11 이상이 필요합니다.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
playwright install chromium
```

## 실행 방법

```powershell
# 스모크 테스트 실행
pytest -m smoke -v

# 브라우저 화면을 보면서 천천히 실행 (동작마다 0.5초 간격)
pytest -m smoke --headed --slowmo 500
```

실행이 끝나면 결과 페이지를 엽니다.

```powershell
start artifacts\index.html
```

상세 로그(`report.html`)까지 보려면 로컬 서버로 엽니다.

```powershell
python -m http.server 8000 --bind 127.0.0.1 --directory artifacts
```

브라우저에서 `http://localhost:8000`에 접속해 아래쪽 `상세 로그`를 누릅니다. 다 보면 터미널에서 `Ctrl+C`로 서버를 끕니다.

> `report.html`을 더블클릭해서 열면 테스트 목록이 비어 보일 수 있습니다. 폴더 경로에 한글이 있으면 `pytest-html`의 스크립트가 주소를 잘못 변환해 브라우저가 실행을 막기 때문입니다.

## 현재 파일 구조

```text
qa-web-guard/
├── .github/workflows/
│   └── test.yml          # 자동 실행과 결과 게시
├── config/
│   └── targets.yaml      # 테스트 대상 URL, 시간 기준, 계정
├── runner/
│   ├── checks.py         # 로그인, 로딩 시간 측정, 이미지 확인
│   ├── driver.py         # 콘솔·JS·HTTP 에러 수집
│   ├── page.py           # 결과 페이지 생성
│   ├── page_template.html # 결과 페이지의 모양
│   └── reporter.py       # 요약·실패 증적 저장, 비밀번호 가리기
├── tests/
│   ├── conftest.py       # 공통 픽스처 (설정, 화면 크기, 증적)과 결과 수집
│   └── test_smoke.py     # 스모크 테스트
├── artifacts/            # 실행 결과 (Git에는 올리지 않음)
├── .gitignore
├── CLAUDE.md             # 프로젝트 규칙과 로드맵
├── pytest.ini            # pytest 설정과 마커
├── requirements.txt      # 패키지 버전
└── README.md
```
