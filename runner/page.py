"""summary.json의 내용으로 결과 페이지(index.html)를 만든다."""

from datetime import datetime
from html import escape
from pathlib import Path
from string import Template

TEMPLATE_PATH = Path(__file__).parent / "page_template.html"

ICONS = {"passed": "✓", "failed": "✕", "error": "!", "skipped": "–"}
LABELS = {"passed": "통과", "failed": "실패", "error": "실행 에러", "skipped": "건너뜀"}


def build_page(summary, output_path):
    """템플릿의 $이름 자리에 실행 결과를 채워 저장한다."""
    measured = [test for test in summary["tests"] if "loading_ms" in test]
    # 가장 긴 막대 옆에도 숫자가 들어갈 자리가 남도록 축을 25% 길게 잡는다.
    axis_max = max([summary["max_ms"]] + [test["loading_ms"] for test in measured]) * 1.25

    finished_at = summary["finished_at"]
    text = Template(TEMPLATE_PATH.read_text(encoding="utf-8")).substitute(
        result=summary["result"],
        icon=ICONS[summary["result"]],
        headline=make_headline(summary),
        finished_at=f"{datetime.fromisoformat(finished_at):%Y-%m-%d %H:%M} (UTC{finished_at[-6:]})",
        duration=summary["duration_seconds"],
        chart=make_chart(measured, summary["max_ms"], axis_max),
        rows="\n".join(make_row(test) for test in summary["tests"]),
    )
    output_path.write_text(text, encoding="utf-8")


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
    loading = f"{test['loading_ms']:,}" if "loading_ms" in test else "–"
    return (
        f'<tr><td class="status"><span class="icon {result}">{ICONS[result]}</span>{LABELS[result]}</td>'
        f"<td>{details}</td><td>{escape(test.get('account', '–'))}</td>"
        f'<td class="num">{loading}</td></tr>'
    )
