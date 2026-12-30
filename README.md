# qa-web-guard

Python과 Playwright로 만드는 로컬 웹 품질 검증 도구입니다. 화면 동작뿐 아니라 로딩 시간, 콘솔 에러, HTTP 4xx/5xx까지 확인하고 결과를 리포트로 남기는 것을 목표로 합니다.

> **현재 상태:** Phase 1 진행 중. 환경과 설정 파일까지 준비했고, 테스트 코드는 아직 없습니다.

## 진행 현황

| 단계 | 내용 | 상태 |
|---|---|---|
| Phase 1 | SauceDemo 스모크 테스트, 로딩 시간 비교, 리포트 | 진행 중 |
| Phase 2 | 팝업, 동적 대기, Flaky 대응 (The Internet) | 예정 |
| Phase 3 | API 응답 검증 (Automation Exercise) | 예정 |
| Phase 4 | SQLite로 데이터 정합성 검증, 실행 간 추세 비교 | 예정 |
| Phase 5 | 문서 마감, 수작업 대비 실행 시간 비교 | 예정 |

### Phase 1 세부 단계

- [x] 개발 환경과 기본 설정
- [x] 테스트 대상 설정 (`config/targets.yaml`)
- [ ] 케이스별 격리, 실패 증적 저장, 콘솔·HTTP 에러 수집
- [ ] 로그인·상품 목록·로딩 시간 스모크 테스트
- [ ] JSON 요약과 HTML 리포트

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
| `problem_user` | UI 결함 탐지 (세부 판정 기준은 미정) |
| `performance_glitch_user` | 로딩 지연 탐지 |

## 설치 방법 (Windows PowerShell)

Python 3.11 이상이 필요합니다.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
playwright install chromium
```

테스트 실행 방법은 첫 테스트를 작성한 뒤 추가합니다.

## 현재 파일 구조

```text
qa-web-guard/
├── config/
│   └── targets.yaml      # 테스트 대상 URL, 시간 기준, 계정
├── .gitignore
├── CLAUDE.md             # 프로젝트 규칙과 로드맵
├── pytest.ini            # pytest 설정과 마커
├── requirements.txt      # 패키지 버전
└── README.md
```
