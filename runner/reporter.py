"""테스트 결과를 파일로 남긴다."""

import json
import re
from datetime import datetime
from pathlib import Path

from runner.page import build_page

ARTIFACTS_DIR = Path(__file__).parent.parent / "artifacts"


def mask_secret(text, secret):
    """결과는 공개 페이지에 올릴 수 있으므로 비밀번호를 ***로 바꾼다."""
    return text.replace(secret, "***")


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def save_failure_evidence(page, test_name, failure, errors):
    """실패 원인을 찾는 데 필요한 정보를 폴더 하나에 모은다. artifacts 기준 경로를 돌려준다."""
    now = datetime.now()
    # 테스트 이름의 [chromium] 같은 기호는 폴더 이름에 쓰기 불편하므로 _로 바꾼다.
    safe_name = re.sub(r"[^\w-]+", "_", test_name).strip("_")
    folder = ARTIFACTS_DIR / "failures" / f"{now:%Y%m%d_%H%M%S_%f}_{safe_name}"
    folder.mkdir(parents=True)

    evidence = {
        "test": test_name,
        "failed_at": now.isoformat(timespec="seconds"),
        "url": page.url,
        "duration_seconds": failure["duration_seconds"],
        "error": failure["error"],
        **errors,
    }
    # 스크린샷 저장이 실패해도 나머지 정보는 남도록 JSON을 먼저 쓴다.
    write_json(folder / "evidence.json", evidence)

    page.screenshot(path=folder / "screenshot.png", full_page=True)
    return folder.relative_to(ARTIFACTS_DIR).as_posix()


def save_summary(tests, started_at, max_ms, all_passed):
    """전체 결과를 summary.json과 index.html로 저장한다. 실행할 때마다 최신 결과로 덮어쓴다."""
    # 다른 시간대의 서버(GitHub Actions)에서 실행해도 헷갈리지 않도록 시간대를 함께 적는다.
    finished_at = datetime.now().astimezone()
    outcomes = [test["result"] for test in tests]

    summary = {
        # 테스트를 읽는 단계에서 에러가 나면 개별 실패가 0건일 수 있어 전체 결과를 따로 둔다.
        "result": "passed" if all_passed else "failed",
        "finished_at": finished_at.isoformat(timespec="seconds"),
        "duration_seconds": round((finished_at - started_at).total_seconds(), 2),
        "total": len(tests),
        "passed": outcomes.count("passed"),
        "failed": outcomes.count("failed"),
        "error": outcomes.count("error"),
        "skipped": outcomes.count("skipped"),
        "max_ms": max_ms,
        "tests": tests,
    }
    ARTIFACTS_DIR.mkdir(exist_ok=True)
    write_json(ARTIFACTS_DIR / "summary.json", summary)
    build_page(summary, ARTIFACTS_DIR / "index.html")
