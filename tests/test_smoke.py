"""SauceDemo 스모크 테스트."""

import pytest
from playwright.sync_api import expect


@pytest.mark.smoke
def test_standard_user_can_login(page, saucedemo):
    """정상 계정으로 로그인하면 상품 목록이 보인다."""
    user = saucedemo["users"]["standard"]
    timeout_ms = saucedemo["timeout_ms"]
    page.set_default_timeout(timeout_ms)

    page.goto(saucedemo["base_url"])

    # data-test는 테스트용으로 붙인 속성이라 디자인이나 문구가 바뀌어도 잘 깨지지 않는다.
    page.locator('[data-test="username"]').fill(user["username"])
    page.locator('[data-test="password"]').fill(saucedemo["password"])
    page.locator('[data-test="login-button"]').click()

    # 고정 시간을 쉬지 않고 요소가 보일 때까지 기다린다. 보이면 바로 다음으로 넘어간다.
    expect(page.locator('[data-test="inventory-list"]')).to_be_visible(timeout=timeout_ms)
    # 목록 틀만 뜨고 상품이 비어 있는 경우를 놓치지 않도록 첫 상품도 확인한다.
    expect(page.locator('[data-test="inventory-item"]').first).to_be_visible(timeout=timeout_ms)
