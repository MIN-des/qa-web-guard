"""SauceDemo 스모크 테스트.

problem_user와 performance_glitch_user는 일부러 결함을 넣은 계정이다.
그 결함을 찾아내면 통과, 찾지 못하면 실패로 본다.
record_property로 남긴 값은 artifacts/summary.json에 들어간다.
"""

import pytest
from playwright.sync_api import expect

from runner.checks import get_product_images, login_and_measure, submit_login
from runner.reporter import make_defect

pytestmark = pytest.mark.smoke


def test_standard_user_sees_products_in_time(page, saucedemo, record_property):
    """정상 계정: 기준 시간 안에 상품이 보이고, 상품마다 이미지가 다르다."""
    user = saucedemo["users"]["standard"]
    record_property("account", user["username"])
    elapsed_ms = login_and_measure(page, saucedemo, user)
    record_property("loading_ms", elapsed_ms)
    images = get_product_images(page)

    assert elapsed_ms <= saucedemo["max_ms"], f"로딩이 느림: {elapsed_ms}ms"
    assert len(images) > 1, "비교할 상품 이미지가 부족함"
    assert len(set(images)) == len(images), f"중복된 상품 이미지가 있음: {images}"


def test_locked_out_user_is_blocked(page, saucedemo, record_property):
    """잠긴 계정: 안내 문구가 나오고 상품 목록으로 넘어가지 않는다."""
    user = saucedemo["users"]["locked_out"]
    record_property("account", user["username"])
    submit_login(page, saucedemo, user)

    expect(page.locator('[data-test="error"]')).to_contain_text(
        user["error_text"], timeout=saucedemo["timeout_ms"]
    )
    expect(page.locator('[data-test="inventory-list"]')).to_have_count(0)


def test_problem_user_image_defect_is_detected(page, saucedemo, record_property):
    """이미지 결함 계정: 모든 상품에 같은 이미지가 나오는 결함을 찾아낸다."""
    user = saucedemo["users"]["problem"]
    record_property("account", user["username"])
    elapsed_ms = login_and_measure(page, saucedemo, user)
    record_property("loading_ms", elapsed_ms)
    images = get_product_images(page)

    assert len(images) > 1, "비교할 상품 이미지가 부족함"
    if len(set(images)) == 1:
        detail = f"상품 {len(images)}개에 모두 같은 이미지가 나옴"
        record_property("defects", [make_defect(page, user, "broken_image", detail)])
    assert len(set(images)) == 1, f"이미지 결함을 찾지 못함: {images}"


def test_performance_glitch_user_delay_is_detected(page, saucedemo, record_property):
    """지연 계정: 상품은 열리지만 기준 시간을 넘는 지연을 찾아낸다."""
    user = saucedemo["users"]["performance_glitch"]
    record_property("account", user["username"])
    elapsed_ms = login_and_measure(page, saucedemo, user)
    # 실패해도 기록이 남도록 판정하기 전에 저장한다.
    record_property("loading_ms", elapsed_ms)

    if elapsed_ms > saucedemo["max_ms"]:
        detail = f"상품이 보일 때까지 {elapsed_ms:,}ms 걸림 (허용 기준 {saucedemo['max_ms']:,}ms)"
        record_property("defects", [make_defect(page, user, "slow_loading", detail)])
    assert elapsed_ms > saucedemo["max_ms"], f"지연을 찾지 못함: {elapsed_ms}ms"
