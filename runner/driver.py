"""브라우저에서 일어나는 에러를 수집한다."""


def collect_errors(page):
    """페이지의 에러를 계속 기록하는 딕셔너리를 돌려준다.

    이벤트는 지나가면 다시 읽을 수 없으므로 page.goto()보다 먼저 호출해야 한다.
    """
    errors = {
        "console_errors": [],  # console.error로 찍힌 메시지
        "js_exceptions": [],  # 코드가 처리하지 못한 자바스크립트 예외
        "http_errors": [],  # 상태 코드 4xx/5xx 응답
    }

    def on_console(message):
        if message.type == "error":
            errors["console_errors"].append(message.text)

    def on_page_error(error):
        errors["js_exceptions"].append(str(error))

    def on_response(response):
        if response.status >= 400:
            errors["http_errors"].append(
                {
                    "status": response.status,
                    "method": response.request.method,
                    "url": response.url,
                }
            )

    page.on("console", on_console)
    page.on("pageerror", on_page_error)
    page.on("response", on_response)
    return errors
