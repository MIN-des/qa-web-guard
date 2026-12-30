"""summary.json의 내용으로 결과 페이지(index.html)를 만든다."""

from datetime import datetime
from html import escape
from pathlib import Path
from string import Template

TEMPLATE_PATH = Path(__file__).parent / "page_template.html"

ICONS = {"passed": "✓", "failed": "✕", "error": "!", "skipped": "–"}
DEFECT_TITLES = {
    "broken_image": "상품 이미지 깨짐",
    "add_to_cart": "장바구니 담기 실패",
    "remove_from_cart": "장바구니 빼기 실패",
    "price_mismatch": "가격 불일치",
    "sorting": "정렬 안 됨",
    "checkout_input": "주문 정보 입력 오류",
    "checkout_blocked": "주문 진행 불가",
    "order_not_completed": "주문 완료 불가",
    "slow_loading": "로딩 지연",
}
LABELS = {"passed": "통과", "failed": "실패", "error": "실행 에러", "skipped": "건너뜀"}


def build_page(summary, output_path):
    """템플릿의 $이름 자리에 실행 결과를 채워 저장한다."""
    measured = pick_slowest(summary["tests"])
    # 가장 긴 막대 옆에도 숫자가 들어갈 자리가 남도록 축을 25% 길게 잡는다.
    axis_max = max([summary["max_ms"]] + [test["loading_ms"] for test in measured]) * 1.25

    defects = collect_defects(summary["tests"])
    defect_headline, defect_note = make_defect_headline(defects)
    finished_at = summary["finished_at"]
    text = Template(TEMPLATE_PATH.read_text(encoding="utf-8")).substitute(
        result=summary["result"],
        icon=ICONS[summary["result"]],
        headline=make_headline(summary),
        finished_at=f"{datetime.fromisoformat(finished_at):%Y-%m-%d %H:%M} (UTC{finished_at[-6:]})",
        duration=summary["duration_seconds"],
        chart=make_chart(measured, summary["max_ms"], axis_max),
        defect_headline=defect_headline,
        defect_note=defect_note,
        defects=make_defects(defects),
        rows="\n".join(make_row(test) for test in summary["tests"]),
    )
    output_path.write_text(text, encoding="utf-8")


def pick_slowest(tests):
    """계정마다 가장 느린 측정값 하나만 고른다. 느렸던 기록이 그래프에서 가려지지 않게 하기 위해서다."""
    slowest = {}
    for test in tests:
        if "loading_ms" not in test:
            continue
        current = slowest.get(test["account"])
        if current is None or test["loading_ms"] > current["loading_ms"]:
            slowest[test["account"]] = test
    return list(slowest.values())


def make_headline(summary):
    if summary["result"] == "passed":
        return f"{summary['total']}개 중 {summary['passed']}개 통과"
    problems = summary["failed"] + summary["error"]
    # 테스트를 시작하기도 전에 멈추면 실패 수가 0이므로 문구를 따로 둔다.
    if problems == 0:
        return "테스트를 끝까지 실행하지 못함"
    return f"{summary['total']}개 중 {problems}개 실패"


def make_chart(measured, max_ms, axis_max):
    if not measured:
        return '<p class="muted">이번 실행에서는 측정된 로딩 시간이 없습니다.</p>'

    rows = []
    for test in measured:
        ms = test["loading_ms"]
        gap = f"{abs(ms - max_ms):,}ms {'느림' if ms > max_ms else '빠름'}"
        rows.append(
            f'<div class="row" tabindex="0"><span class="name">{escape(test["account"])}</span>'
            f'<div class="track"><div class="bar" style="width:{ms / axis_max:.2%}"></div>{ms:,}</div>'
            f'<div class="tip">{ms:,}ms · 허용 기준 {max_ms:,}ms보다 {gap}</div></div>'
        )
    limit = f'<div class="limit"><span>허용 기준 {max_ms:,}ms</span></div>'
    # 기준선의 가로 위치(0~1)를 CSS 변수로 넘긴다. 위치 계산은 템플릿의 .limit에서 한다.
    return f'<div class="plot" style="--limit:{max_ms / axis_max:.4f}">{"".join(rows)}{limit}</div>'


def collect_defects(tests):
    """{계정: {결함 종류: 결함}} 형태로 모은다. 여러 테스트가 같은 결함을 찾아도 한 건으로 센다."""
    accounts = {}
    for test in tests:
        for defect in test.get("defects", []):
            accounts.setdefault(test["account"], {}).setdefault(defect["kind"], defect)
    return accounts


def make_defect_headline(defects):
    """테스트의 통과·실패와 별개로, 사이트에서 발생한 결함 수를 보여 준다."""
    found = [defect for kinds in defects.values() for defect in kinds.values()]
    if not found:
        return '<span class="icon passed">✓</span>0건', "이번 실행에서 찾은 결함이 없음"
    new = len([defect for defect in found if not defect["known"]])
    return (
        f'<span class="icon defect">!</span>{len(found)}건 발생',
        f"알려진 결함 {len(found) - new}건 · 새 결함 {new}건",
    )


def make_defects(defects):
    """찾은 결함을 계정별로 묶어 사진과 함께 보여 준다."""
    groups = []
    for account, kinds in defects.items():
        cards = "".join(make_defect_card(defect) for defect in kinds.values())
        groups.append(f'<h3>{escape(account)} · {len(kinds)}건</h3><div class="cards">{cards}</div>')
    return "".join(groups) or '<p class="muted">이번 실행에서는 찾은 결함이 없습니다.</p>'


def make_defect_card(defect):
    title = DEFECT_TITLES[defect["kind"]]
    new_mark = "" if defect["known"] else '<span class="new">새 결함</span> '
    image = escape(defect["screenshot"])
    return (
        f'<figure><a href="{image}"><img src="{image}" alt="{title} 화면" loading="lazy"></a>'
        f'<figcaption>{new_mark}<strong>{title}</strong>'
        f'<span class="muted">{escape(defect["detail"])}</span></figcaption></figure>'
    )


def make_row(test):
    result = test["result"]
    # 에러 메시지에는 <, > 같은 문자가 들어올 수 있어 escape로 글자 그대로 보이게 한다.
    details = f"<p>{escape(test.get('title') or test['name'])}</p>"
    if "error" in test:
        details += f'<p class="muted">{escape(test["error"])}</p>'
    if "evidence" in test:
        folder = escape(test["evidence"])
        details += (
            f'<p><a href="{folder}/screenshot.png">실패 화면</a> · '
            f'<a href="{folder}/evidence.json">실패 정보</a></p>'
        )
    # 결함을 세지 않는 테스트는 –, 점검했지만 없으면 없음으로 구분한다.
    defect_text = "–"
    if "defects" in test:
        count = len(test["defects"])
        defect_text = f'<span class="icon defect">!</span>{count}건 발생' if count else "없음"
    photo = "–"
    if "screenshot" in test:
        image = escape(test["screenshot"])
        photo = f'<a href="{image}"><img class="thumb" src="{image}" alt="테스트가 끝난 화면" loading="lazy"></a>'
    loading = f"{test['loading_ms']:,}" if "loading_ms" in test else "–"
    return (
        f'<tr><td class="status"><span class="icon {result}">{ICONS[result]}</span>{LABELS[result]}</td>'
        f'<td class="status">{defect_text}</td>'
        f"<td>{details}</td><td>{escape(test.get('account', '–'))}</td>"
        f'<td class="num">{loading}</td><td>{photo}</td></tr>'
    )
