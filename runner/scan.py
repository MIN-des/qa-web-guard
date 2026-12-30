"""상품 화면부터 주문까지 돌며 결함을 찾는다.

계정마다 다른 검사를 하지 않는다. 모든 계정에 같은 점검을 적용해야
미리 알지 못한 결함도 찾을 수 있기 때문이다.
"""

from playwright.sync_api import expect

INVENTORY = '[data-test="inventory-item"]'
NAME = '[data-test="inventory-item-name"]'
PRICE = '[data-test="inventory-item-price"]'
ADD_BUTTON = 'button[data-test^="add-to-cart"]'
REMOVE_BUTTON = 'button[data-test^="remove"]'


def find_defects(page, config, user, report):
    """로그인이 끝난 상품 화면에서 시작한다. 결함을 찾을 때마다 report(종류, 설명)를 부른다."""
    # 점검 항목은 모든 계정이 같고, 기다리는 시간만 계정별로 다르게 정할 수 있다.
    wait_ms = user.get("scan_wait_ms", config["scan_wait_ms"])
    check_images(page, config["broken_image"], report)
    check_add_to_cart(page, wait_ms, report)
    price_is_correct = check_cart_prices(page, config["timeout_ms"], report)
    check_remove_from_cart(page, wait_ms, report)
    check_sorting(page, wait_ms, price_is_correct, report)
    check_checkout(page, wait_ms, report)


def happens(assertion, *args, timeout):
    """기대한 상태가 되면 True, 제한 시간까지 안 되면 False. 결함을 찾아도 점검을 계속하기 위해 쓴다."""
    try:
        assertion(*args, timeout=timeout)
        return True
    except AssertionError:
        return False


def click_all(page, selector):
    """버튼을 누르면 이름이 바뀌어 목록에서 빠지므로, 이름을 먼저 모아 두고 하나씩 누른다."""
    names = [button.get_attribute("data-test") for button in page.locator(selector).all()]
    for name in names:
        page.locator(f'[data-test="{name}"]').click()


def check_images(page, broken_image, report):
    broken = 0
    for image in page.locator(f"{INVENTORY} img").all():
        if broken_image in image.get_attribute("src"):
            broken += 1
    if broken:
        report("broken_image", f"상품 이미지 {broken}개가 '찾을 수 없음' 이미지로 나옴")


def check_add_to_cart(page, wait_ms, report):
    click_all(page, ADD_BUTTON)
    # 정상이면 담기 버튼이 모두 빼기 버튼으로 바뀐다.
    add_buttons = page.locator(ADD_BUTTON)
    if not happens(expect(add_buttons).to_have_count, 0, timeout=wait_ms):
        report("add_to_cart", f"상품 {add_buttons.count()}개가 장바구니에 담기지 않음")


def check_cart_prices(page, timeout_ms, report):
    """목록과 장바구니의 가격을 비교한다. 정답 가격을 몰라도 둘이 다르면 결함이다."""
    page.locator('[data-test="shopping-cart-link"]').click()
    expect(page.locator('[data-test="checkout"]')).to_be_visible(timeout=timeout_ms)
    names = page.locator(NAME).all_inner_texts()
    cart_prices = dict(zip(names, page.locator(PRICE).all_inner_texts()))

    page.locator('[data-test="continue-shopping"]').click()
    # 장바구니의 상품도 inventory-item이라는 이름을 쓴다. 화면이 바뀌기 전에 통과하지 않도록
    # 상품 화면에만 있는 inventory-list를 기다린다.
    expect(page.locator('[data-test="inventory-list"]')).to_be_visible(timeout=timeout_ms)
    # 목록 가격은 화면을 열 때마다 바뀔 수 있다. 설명과 사진의 가격이 같도록 사진을 찍을 화면에서 읽는다.
    names = page.locator(NAME).all_inner_texts()
    list_prices = dict(zip(names, page.locator(PRICE).all_inner_texts()))

    wrong = [name for name, price in cart_prices.items() if price != list_prices[name]]
    if wrong:
        name = wrong[0]
        report(
            "price_mismatch",
            f"상품 {len(wrong)}개의 가격이 목록과 장바구니에서 다름 "
            f"(예: {name}, 목록 {list_prices[name]} / 장바구니 {cart_prices[name]})",
        )
    return not wrong


def check_remove_from_cart(page, wait_ms, report):
    click_all(page, REMOVE_BUTTON)
    remove_buttons = page.locator(REMOVE_BUTTON)
    if not happens(expect(remove_buttons).to_have_count, 0, timeout=wait_ms):
        report("remove_from_cart", f"상품 {remove_buttons.count()}개가 장바구니에서 빠지지 않음")


def check_sorting(page, wait_ms, price_is_correct, report):
    menu = page.locator('[data-test="product-sort-container"]')
    broken = []

    names = page.locator(NAME)
    expected_names = sorted(names.all_inner_texts(), reverse=True)
    menu.select_option("za")
    if not happens(expect(names).to_have_text, expected_names, timeout=wait_ms):
        broken.append("이름 역순")

    # 가격 표시가 틀리면 정렬도 틀려 보인다. 원인이 같은 결함을 두 번 세지 않도록 건너뛴다.
    if price_is_correct:
        prices = page.locator(PRICE)
        expected_prices = sorted(prices.all_inner_texts(), key=lambda text: float(text.strip("$")))
        menu.select_option("lohi")
        if not happens(expect(prices).to_have_text, expected_prices, timeout=wait_ms):
            broken.append("낮은 가격순")

    if broken:
        report("sorting", f"정렬을 바꿔도 순서가 맞지 않음 ({', '.join(broken)})")


def check_checkout(page, wait_ms, report):
    # 앞에서 장바구니를 비웠으면 주문할 상품을 하나 담는다.
    if page.locator(REMOVE_BUTTON).count() == 0:
        page.locator(ADD_BUTTON).first.click()
    page.locator('[data-test="shopping-cart-link"]').click()
    page.locator('[data-test="checkout"]').click()

    values = {"firstName": "Kim", "lastName": "Test", "postalCode": "12345"}
    for field, value in values.items():
        page.locator(f'[data-test="{field}"]').fill(value)
    wrong = []
    for field, value in values.items():
        if not happens(expect(page.locator(f'[data-test="{field}"]')).to_have_value, value, timeout=wait_ms):
            wrong.append(field)
    if wrong:
        report("checkout_input", f"주문 정보가 입력한 대로 들어가지 않음 ({', '.join(wrong)})")

    page.locator('[data-test="continue"]').click()
    finish = page.locator('[data-test="finish"]')
    if not happens(expect(finish).to_be_visible, timeout=wait_ms):
        # 입력 결함 때문에 막힌 것이면 이미 기록했으므로 다시 세지 않는다.
        if not wrong:
            report("checkout_blocked", "주문 정보를 입력해도 다음 단계로 넘어가지 않음")
        return

    finish.click()
    if not happens(expect(page.locator('[data-test="complete-header"]')).to_be_visible, timeout=wait_ms):
        report("order_not_completed", "주문 완료 버튼을 눌러도 주문이 끝나지 않음")
