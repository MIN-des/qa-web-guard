"""모든 계정에 같은 점검을 돌려 결함을 찾고, 이미 알려진 결함 목록과 비교한다."""

import pytest

from runner.checks import login_and_measure
from runner.reporter import make_defect
from runner.scan import find_defects


@pytest.mark.regression
# locked_out은 로그인할 수 없어 점검 대상이 아니다. 차단 여부는 test_smoke.py에서 확인한다.
@pytest.mark.parametrize(
    "account", ["standard", "problem", "error", "visual", "performance_glitch"]
)
def test_only_known_defects_exist(page, saucedemo, record_property, account):
    """전체 기능 점검: 찾은 결함이 알려진 결함 목록과 같다."""
    user = saucedemo["users"][account]
    known = user["known_defects"]
    defects = []
    record_property("account", user["username"])
    # 점검이 중간에 멈춰도 그때까지 찾은 결함이 남도록 빈 목록을 먼저 등록한다.
    record_property("defects", defects)

    def report(kind, detail):
        defects.append(make_defect(page, user, kind, detail))

    elapsed_ms = login_and_measure(page, saucedemo, user)
    record_property("loading_ms", elapsed_ms)
    if elapsed_ms > saucedemo["max_ms"]:
        report("slow_loading", f"상품이 보일 때까지 {elapsed_ms:,}ms 걸림 (허용 기준 {saucedemo['max_ms']:,}ms)")
    find_defects(page, saucedemo, user, report)

    found = [defect["kind"] for defect in defects]
    new = sorted(set(found) - set(known))
    gone = sorted(set(known) - set(found))
    assert not new, f"새로운 결함을 발견함: {new}"
    assert not gone, f"알려진 결함이 더는 나오지 않음(고쳐졌다면 목록에서 삭제): {gone}"
