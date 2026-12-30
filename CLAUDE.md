# CLAUDE.md — Web QA Test Automation Project Guide

이 문서는 **포트폴리오용 Python 웹 테스트 자동화 프로젝트**에서 Claude와 협업할 때 항상 지켜야 할 기준, 기술 스택, 아키텍처, 구현 순서 및 확장 계획을 정의합니다.

---

## 1. 프로젝트 목표 및 협업 원칙

- **목표:** 단순 클릭 스크립트가 아니라 **"설정 분리(`targets.yaml`) + 명시적 대기 + 관측성(로딩 시간/콘솔·네트워크 에러) + 리포트 자동화"**가 갖춰진 로컬 품질 검증 도구(`qa-web-guard`) 구축.
- **사용자 수준:** Python 입문자. 모든 코드는 읽기 쉽고 과도한 추상화를 피할 것.
- **응답 원칙:**
  - 한 번에 전체 프레임워크를 쏟아내지 말고, **파일 단위·단계 단위**로 끊어 제안하고 설명할 것.
  - 코드를 작성하거나 수정할 때는 **"왜 이 방식/로케이터/대기 조건을 선택했는지"** 한두 줄로 함께 설명할 것.
  - 포트폴리오 면접 방어가 가능하도록 **Flaky(간헐적 실패) vs 실제 Bug 분류 기준**과 **설계 근거**를 코드/주석/`README.md`에 반영할 것.

---

## 2. 개발 환경 및 기술 스택 (Windows 기준)

- **OS / 에디터:** Windows 10/11 (PowerShell 기준 명령어 제공), VS Code
- **언어:** Python 3.11+ (가상환경 `.venv` 필수)
- **핵심 스택:**
  - `playwright` + `pytest-playwright` — 웹 자동화(동기 `sync_api` 기준, 초보자 가독성 우선)
  - `pytest` — 테스트 러너, 픽스처(격리), 마커(`smoke`, `regression`, `flaky_check`)
  - `PyYAML` — 대상 URL, 타임아웃, 로딩 임계값(`max_ms`), 뷰포트 등을 코드와 분리
  - `pytest-html` 및 자체 JSON 요약기 — 실행 결과 리포트 및 실패 증적 보관
  - GitHub Actions + GitHub Pages — 테스트 자동 실행 및 결과 페이지 게시(Phase 1 마지막 단계)
- **향후 확장 스택(2차 이후):**
  - API 연계: `requests` 또는 Playwright `APIRequestContext`
  - DB/데이터 검증: `sqlite3`(로컬 검증용) 또는 읽기 전용 DB 커넥터(`psycopg`/`pymysql`)

### Windows(PowerShell) 초기 셋업 명령어 기준
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
playwright install chromium
```

---

## 3. 권장 디렉터리 구조

```text
qa-web-guard/
├── .github/workflows/        # 테스트 자동 실행 및 결과 페이지 게시
├── config/
│   └── targets.yaml          # 대상 URL, 뷰포트, 타임아웃, 로딩 임계값, 계정 정보(민감정보 제외)
├── runner/
│   ├── driver.py             # 브라우저/컨텍스트 초기화, 팝업 핸들러, 콘솔/네트워크 이벤트 수집
│   ├── checks.py             # 필수 UI 노출, 로딩 시간 측정, HTTP 4xx/5xx 및 콘솔 에러 검증
│   └── reporter.py           # JSON/HTML 요약 리포트 및 실패 증적(스크린샷/URL/에러) 저장
├── tests/
│   ├── conftest.py           # pytest 픽스처 (케이스별 컨텍스트 격리, 실패 훅)
│   └── test_smoke.py         # 스모크 테스트 진입점
├── artifacts/                # 실행 결과물(리포트, 스크린샷) — .gitignore 필수
├── .gitignore
├── pytest.ini                # 마커(smoke 등) 등록, 테스트 폴더 지정
├── requirements.txt
├── CLAUDE.md
└── README.md
```

---

## 4. 핵심 구현 규칙 (절대 준수)

1. **고정 대기(`time.sleep`, `wait_for_timeout`) 금지**
   - 반드시 Playwright의 자동 대기 또는 `expect(...)` / `wait_for(state="visible")` / `wait_for_load_state(...)` 등 **명시적 상태 조건**으로 대기한다.
2. **견고한 로케이터 우선순위**
   - `data-test` / `data-testid` → `get_by_role` / `get_by_label` / `get_by_text` → 안정적인 CSS 순으로 사용한다.
   - 깨지기 쉬운 절대 XPath나 동적 클래스명은 피한다.
3. **설정과 코드의 분리**
   - URL, 기대 문구, 허용 로딩 시간(`max_ms`), 타임아웃 등은 `config/targets.yaml`에 두고 코드에 하드코딩하지 않는다.
4. **테스트 간 독립성·격리**
   - 테스트 케이스마다 브라우저 컨텍스트(쿠키·로컬스토리지)를 새로 열어 이전 테스트의 오염을 막는다.
   - `pytest-playwright`의 `page` 픽스처가 이미 이 격리를 제공하므로 직접 구현하지 않고 사용한다.
5. **실패 증적 세트 저장**
   - 테스트 실패 시 `artifacts/` 아래에 **① 현재 URL, ② 콘솔 에러 및 HTTP 4xx/5xx 목록, ③ 실패 시점 스크린샷, ④ 소요 시간**을 한 세트로 남긴다.
6. **Flaky vs Bug 구분**
   - 네트워크 지연이나 애니메이션 중 클릭 실패처럼 환경성 가능성이 있는 실패는 태그·로그로 구분해 기록한다. 무조건적인 재시도(`rerun`)로 덮지 않는다.
7. **결함 계정의 합격 기준**
   - `problem_user`, `performance_glitch_user`는 의도적으로 결함이 있는 계정이다. **결함을 탐지하면 통과**로 본다.
8. **파일 인코딩**
   - 텍스트 파일(YAML·JSON 등)을 열 때 항상 `encoding="utf-8"`을 지정한다. (한글 Windows 기본값은 cp949)
9. **계정 정보**
   - 공개된 데모 비밀번호만 `targets.yaml`에 둔다. 실제 계정은 환경 변수로 분리한다.

---

## 5. 대상 데모 사이트 및 단계별 구현 로드맵

### Phase 1 — 스모크 루프 & 성능 비교 (현재 시작 단계)
- **대상:** **SauceDemo** (`https://www.saucedemo.com/`)
  - `standard_user` (정상 기준선)
  - `locked_out_user` (차단 예외 흐름)
  - `problem_user` (UI 버그 탐지)
  - `performance_glitch_user` (로딩 지연 임계값 검증)
- **구현 내용:**
  1. `config/targets.yaml` 스키마 작성
  2. `conftest.py`에서 컨텍스트 격리 + 실패 시 스크린샷/URL 저장, 콘솔·HTTP 에러 기본 수집(`runner/driver.py`)
  3. `test_smoke.py`에서 로그인·목록·로딩 시간 측정 검증
  4. `artifacts/summary.json` 및 `pytest-html` 리포트 생성
  5. GitHub Actions로 push마다 테스트를 실행하고, 결과를 GitHub Pages 정적 페이지로 게시
     - 표시 항목: 통과·실패 수, 마지막 실행 시각, 계정별 로딩 시간 비교, 실패 증적
     - 서버·로그인·DB가 있는 별도 웹사이트는 만들지 않는다. (QA 역량에 집중하기 위함)

### Phase 2 — 팝업·동적 대기·Flaky 대응 강화
- **대상:** **The Internet** (`https://the-internet.herokuapp.com/`)
  - UI Testing Playground는 2026-12-30 확인 시 `https` 인증서 오류가 있어 제외
- **구현 내용:**
  1. JS Alert/모달 팝업 처리, 동적 ID·지연 노출 요소 2~3건 추가
  2. 콘솔 에러 및 HTTP 4xx/5xx 응답 수집기(`runner/driver.py`) 고도화
  3. Flaky 발생 원인과 명시적 대기 전환 사례 1~2건을 `README.md`에 기록

### Phase 3 — API 연계 확장
- **대상:** **Automation Exercise** (`https://automationexercise.com/`) 등 REST API 제공 데모
- **구현 내용:**
  1. UI 로그인/장바구니/검색 액션 뒤 핵심 API 응답 상태 코드 및 필수 필드(스키마) 검증
  2. UI 실패 시 API 응답 문제인지 프런트엔드 렌더링 문제인지 분리하는 체크 로직 추가

### Phase 4 — DB / 데이터 정합성 검증 확장
- **구현 내용:**
  1. 로컬 테스트 결과(`summary.json`) 또는 모의 주문 데이터를 SQLite에 적재하거나, 테스트 전후 상태 비교용 읽기 전용 검증 쿼리 모듈(`runner/db_check.py`) 추가
  2. 테스트 실행 간 회귀 추세(평균 로딩 시간, 실패율 변화)를 비교할 수 있는 기반 마련

### Phase 5 — 포트폴리오 마감
- `README.md`에 실행 방법(Windows 기준), 디렉터리 구조, 아키텍처 요약, Flaky 완화 사례, **수작업 대비 실행 시간 비교표** 작성.

---

## 6. 작업 시 Claude에게 요청하는 체크리스트

새 기능을 만들 때는 아래 순서를 따른다.
1. 변경할 파일 목록과 목적을 먼저 2~3줄로 확인받는다.
2. Windows PowerShell 기준으로 실행·검증 명령어를 함께 제시한다.
3. 에러가 나면 전체 로그 대신 **실패한 테스트명, 예외 메시지, 관련 파일**을 기준으로 원인을 좁힌다.