"""验证 finally 块中的直接循环跳转及其匹配边界。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_FINALLY_LOOP_CONTROL"
MESSAGE = "finally 中的 break 或 continue 可能让异常无法继续向外传播。"


@pytest.mark.parametrize(
    ("code", "lines"),
    [
        ("for item in items:\n    try:\n        work(item)\n    finally:\n        break\n", [5]),
        ("while ready():\n    try:\n        work()\n    finally:\n        continue\n", [5]),
        (
            "async def process():\n"
            "    async for item in items:\n"
            "        try:\n"
            "            await work(item)\n"
            "        finally:\n"
            "            continue\n",
            [6],
        ),
        (
            "for item in items:\n"
            "    try:\n"
            "        work(item)\n"
            "    except* ValueError:\n"
            "        handle()\n"
            "    finally:\n"
            "        break\n",
            [7],
        ),
        (
            "for item in items:\n"
            "    try:\n"
            "        work(item)\n"
            "    finally:\n"
            "        cleanup()\n"
            "        continue\n"
            "        break\n",
            [6, 7],
        ),
    ],
)
def test_reports_each_direct_finally_loop_control(code: str, lines: list[int]) -> None:
    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "warning", "line": line, "message": MESSAGE}
        for line in lines
    ]


@pytest.mark.parametrize(
    "code",
    [
        "for item in items:\n    break\n",
        (
            "for item in items:\n"
            "    try:\n"
            "        break\n"
            "    except ValueError:\n"
            "        continue\n"
            "    finally:\n"
            "        cleanup()\n"
        ),
        (
            "try:\n"
            "    work()\n"
            "finally:\n"
            "    for item in items:\n"
            "        if item:\n"
            "            continue\n"
            "        break\n"
        ),
        (
            "for item in items:\n"
            "    try:\n"
            "        work(item)\n"
            "    finally:\n"
            "        if ready():\n"
            "            continue\n"
        ),
    ],
)
def test_excludes_jumps_outside_direct_finally_statements(code: str) -> None:
    assert review_python(code) == []


def test_nested_finally_is_checked_and_return_keeps_its_rule() -> None:
    code = (
        "def process():\n"
        "    try:\n"
        "        work()\n"
        "    finally:\n"
        "        for item in items:\n"
        "            try:\n"
        "                close(item)\n"
        "            finally:\n"
        "                break\n"
        "        return 1\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        (RULE_ID, 9),
        ("PY_FINALLY_RETURN", 10),
    ]


def test_finally_loop_control_source_is_not_executed(tmp_path: Path) -> None:
    target = tmp_path / "must-not-exist.txt"
    code = (
        "from pathlib import Path\n"
        "for item in [1]:\n"
        "    try:\n"
        f"        Path({str(target)!r}).touch()\n"
        "    finally:\n"
        "        break\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 6)]
    assert not target.exists()
