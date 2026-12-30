"""SauceDemo 화면을 조작하고 상태를 측정한다. 합격 여부는 테스트 파일에서 판단한다."""

import time

from playwright.sync_api import expect


def submit_login(page, config, user):
    """로그인 화면을 열고 계정을 입력한 뒤 버튼을 누른다. 버튼을 누르기 직전 시각을 돌려준다."""
    page.set_default_timeout(config["timeout_ms"])
    page.goto(config["base_url"])

    # data-test는 테스트용으로 붙인 속성이라 디자인이나 문구가 바뀌어도 잘 깨지지 않는다.
    page.locator('[data-test="username"]').fill(user["username"])
    page.locator('[data-test="password"]').fill(config["password"])

    # 첫 화면을 여는 시간은 계정과 관계없으므로 클릭 직전부터 잰다.
    clicked_at = time.perf_counter()
    page.locator('[data-test="login-button"]').click()
    return clicked_at


def login_and_measure(page, config, user):
    """로그인하고, 버튼을 누른 때부터 상품이 보일 때까지 걸린 시간(ms)을 돌려준다."""
    clicked_at = submit_login(page, config, user)

    # 고정 시간을 쉬지 않고 상품이 보일 때까지만 기다린다. timeout_ms를 넘으면 실패한다.
    # 목록 틀만 뜨고 상품이 비어 있는 경우를 놓치지 않도록 첫 상품을 기준으로 본다.
    first_item = page.locator('[data-test="inventory-item"]').first
    expect(first_item).to_be_visible(timeout=config["timeout_ms"])
    return round((time.perf_counter() - clicked_at) * 1000)


def get_product_images(page):
    """상품 이미지의 파일 경로를 화면에 나온 순서대로 돌려준다."""
    images = page.locator('[data-test="inventory-item"] img')
    return [image.get_attribute("src") for image in images.all()]
