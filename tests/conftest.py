"""모든 테스트가 함께 쓰는 픽스처(준비물)와 훅을 모아 둔 파일. pytest가 자동으로 읽는다."""

import html
from datetime import datetime
from pathlib import Path

import pytest
import yaml

from runner.driver import collect_errors
from runner.reporter import (
    mask_secret,
    save_failure_evidence,
    save_screenshot,
    save_summary,
)

# 어느 폴더에서 pytest를 실행해도 찾을 수 있도록 이 파일 위치를 기준으로 경로를 만든다.
CONFIG_PATH = Path(__file__).parent.parent / "config" / "targets.yaml"
with open(CONFIG_PATH, encoding="utf-8") as config_file:
    CONFIG = yaml.safe_load(config_file)

STARTED_AT = datetime.now().astimezone()
RESULTS = {}  # 테스트 이름 -> 결과. 모든 테스트가 끝나면 summary.json으로 저장한다.


# ---------- 픽스처 ----------


@pytest.fixture(scope="session")
def saucedemo():
    """targets.yaml의 saucedemo 설정."""
    return CONFIG["saucedemo"]


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args, saucedemo):
    """pytest-playwright의 기본 컨텍스트 옵션에 화면 크기만 덧붙인다.

    테스트마다 새 컨텍스트를 여는 격리는 page 픽스처가 이미 해 주므로 직접 만들지 않는다.
    """
    return {**browser_context_args, "viewport": saucedemo["viewport"]}


@pytest.fixture
def page(page, request, record_property):
    """pytest-playwright의 page에 에러 수집, 마지막 화면과 실패 증적 저장을 더한다.

    이름을 그대로 써서 테스트 코드를 고치지 않아도 모든 테스트에 적용된다.
    """
    errors = collect_errors(page)
    yield page

    # 이 시점에는 브라우저가 아직 열려 있어 테스트가 끝난 화면을 그대로 찍을 수 있다.
    record_property("screenshot", save_screenshot(page, request.node.name))
    failure = getattr(request.node, "failure", None)
    if failure:
        folder = save_failure_evidence(page, request.node.name, failure, errors)
        record_property("evidence", folder)
        print(f"실패 증적: artifacts/{folder}")


# ---------- 훅: pytest가 정해진 시점에 자동으로 부르는 함수 ----------


def pytest_runtest_setup(item):
    """테스트 함수의 설명(docstring) 첫 줄을 결과 페이지에 보여 줄 제목으로 남긴다."""
    description = item.function.__doc__
    if description:
        item.user_properties.append(("title", description.split("\n")[0]))


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    """실패 정보를 item에 적어 둔다. 픽스처는 실패 여부를 직접 알 수 없기 때문이다."""
    report = yield
    if report.failed:
        error = mask_secret(str(call.excinfo.value), CONFIG["saucedemo"]["password"])
        # 요약에는 첫 줄만 넣는다. 전체 내용은 evidence.json과 report.html에 있다.
        report.user_properties.append(("error", error.split("\n")[0]))
        if report.when == "call":
            item.failure = {
                "duration_seconds": round(report.duration, 2),
                "error": error,
            }
    return report


def pytest_runtest_logreport(report):
    """테스트 하나당 준비(setup)·본문(call)·정리(teardown) 때 세 번 불린다. 결과를 하나로 합친다."""
    result = RESULTS.setdefault(report.nodeid, {"name": report.nodeid, "result": "passed"})

    if report.when == "call":
        result["result"] = report.outcome
        result["duration_seconds"] = round(report.duration, 2)
    elif report.skipped:
        result["result"] = "skipped"
    elif report.failed and result["result"] != "failed":
        # 준비나 정리 중의 실패는 검증 실패(failed)와 원인이 다르므로 error로 구분한다.
        result["result"] = "error"

    # 테스트가 record_property로 남긴 값(계정, 로딩 시간 등)을 옮긴다. 먼저 난 에러를 우선한다.
    for key, value in report.user_properties:
        result.setdefault(key, value)


def pytest_sessionfinish(session, exitstatus):
    """모든 테스트가 끝나면 요약을 저장한다."""
    if session.config.option.collectonly:
        return
    max_ms = CONFIG["saucedemo"]["max_ms"]
    save_summary(list(RESULTS.values()), STARTED_AT, max_ms, all_passed=exitstatus == 0)


def pytest_html_results_table_html(data):
    """HTML 리포트의 상세 로그에서도 비밀번호를 가린다."""
    # 이 시점의 로그는 &, < 같은 문자가 HTML용으로 바뀌어 있어 비밀번호도 똑같이 바꿔서 찾는다.
    password = html.escape(CONFIG["saucedemo"]["password"])
    data[:] = [mask_secret(log, password) for log in data]
