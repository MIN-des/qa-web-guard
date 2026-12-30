"""모든 테스트가 함께 쓰는 픽스처(준비물)를 모아 둔 파일. pytest가 자동으로 읽는다."""

from pathlib import Path

import pytest
import yaml

from runner.driver import collect_errors
from runner.reporter import save_failure_evidence

# 어느 폴더에서 pytest를 실행해도 찾을 수 있도록 이 파일 위치를 기준으로 경로를 만든다.
CONFIG_PATH = Path(__file__).parent.parent / "config" / "targets.yaml"


@pytest.fixture(scope="session")
def saucedemo():
    """targets.yaml의 saucedemo 설정. 내용이 바뀌지 않으므로 전체 실행에서 한 번만 읽는다."""
    with open(CONFIG_PATH, encoding="utf-8") as file:
        return yaml.safe_load(file)["saucedemo"]


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args, saucedemo):
    """pytest-playwright의 기본 컨텍스트 옵션에 화면 크기만 덧붙인다.

    테스트마다 새 컨텍스트를 여는 격리는 page 픽스처가 이미 해 주므로 직접 만들지 않는다.
    """
    return {**browser_context_args, "viewport": saucedemo["viewport"]}


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    """테스트 본문이 실패하면 그 정보를 item에 적어 둔다. 픽스처는 실패 여부를 직접 알 수 없기 때문이다."""
    report = yield
    if report.when == "call" and report.failed:
        item.failure = {
            "duration_seconds": round(report.duration, 2),
            "error": str(call.excinfo.value),
        }
    return report


@pytest.fixture
def page(page, request):
    """pytest-playwright의 page에 에러 수집과 실패 증적 저장을 더한다.

    이름을 그대로 써서 테스트 코드를 고치지 않아도 모든 테스트에 적용된다.
    """
    errors = collect_errors(page)
    yield page

    # 이 시점에는 브라우저가 아직 열려 있어 실패한 화면을 그대로 찍을 수 있다.
    failure = getattr(request.node, "failure", None)
    if failure:
        folder = save_failure_evidence(page, request.node.name, failure, errors)
        print(f"실패 증적: {folder}")
