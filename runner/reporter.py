"""테스트 결과를 파일로 남긴다."""

import json
import re
from datetime import datetime
from pathlib import Path

FAILURES_DIR = Path(__file__).parent.parent / "artifacts" / "failures"


def save_failure_evidence(page, test_name, failure, errors):
    """실패 원인을 찾는 데 필요한 정보를 폴더 하나에 모아 저장하고 그 경로를 돌려준다."""
    now = datetime.now()
    # 테스트 이름의 [chromium] 같은 기호는 폴더 이름에 쓰기 불편하므로 _로 바꾼다.
    safe_name = re.sub(r"[^\w-]+", "_", test_name).strip("_")
    folder = FAILURES_DIR / f"{now:%Y%m%d_%H%M%S_%f}_{safe_name}"
    folder.mkdir(parents=True)

    # Playwright가 붙이는 화면 스냅샷에는 입력한 비밀번호가 그대로 들어가므로 잘라 낸다.
    # 화면 상태는 스크린샷으로 확인한다. (비밀번호 칸은 가려져서 찍힌다)
    error = failure["error"].split("Aria snapshot:")[0].strip()

    evidence = {
        "test": test_name,
        "failed_at": now.isoformat(timespec="seconds"),
        "url": page.url,
        "duration_seconds": failure["duration_seconds"],
        "error": error,
        **errors,
    }
    # 스크린샷 저장이 실패해도 나머지 정보는 남도록 JSON을 먼저 쓴다.
    with open(folder / "evidence.json", "w", encoding="utf-8") as file:
        json.dump(evidence, file, ensure_ascii=False, indent=2)

    page.screenshot(path=folder / "screenshot.png", full_page=True)
    return folder
