"""验证 finally 中直接 return 的范围、行号及静态分析行为。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_FINALLY_RETURN"
MESSAGE = "finally 中的 return 可能覆盖原返回值或抑制异常。"


@pytest.mark.parametrize(
    ("code", "lines"),
    [
        ("def run():\n    try:\n        return 1\n    finally:\n        return 2\n", [5]),
        ("def run():\n    try:\n        work()\n    finally:\n        return\n", [5]),
        ("async def run():\n    try:\n        await work()\n    finally:\n        return 2\n", [5]),
        (
            "def run():\n"
            "    try:\n"
            "        work()\n"
            "    except* ValueError:\n"
            "        handle()\n"
            "    finally:\n"
            "        cleanup()\n"
            "        return\n",
            [8],
        ),
        (
            "def run():\n    try:\n        work()\n    finally:\n        return 1\n        return 2\n",
            [5, 6],
        ),
    ],
)
def test_reports_each_direct_finally_return(code: str, lines: list[int]) -> None:
    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "warning", "line": line, "message": MESSAGE}
        for line in lines
    ]


@pytest.mark.parametrize(
    "code",
    [
        "def run():\n    return 1\n",
        (
            "def run():\n"
            "    try:\n"
            "        return 1\n"
            "    except ValueError:\n"
            "        return 2\n"
            "    else:\n"
            "        return 3\n"
            "    finally:\n"
            "        cleanup()\n"
        ),
        "def run():\n    try:\n        return 1\n    except ValueError:\n        return 2\n",
        (
            "def run(ready):\n"
            "    try:\n"
            "        work()\n"
            "    finally:\n"
            "        if ready:\n"
            "            return 1\n"
        ),
        (
            "def run(items):\n"
            "    try:\n"
            "        work()\n"
            "    finally:\n"
            "        for item in items:\n"
            "            return item\n"
        ),
        (
            "def run():\n"
            "    try:\n"
            "        work()\n"
            "    finally:\n"
            "        def cleanup():\n"
            "            return 1\n"
        ),
        (
            "def run():\n"
            "    try:\n"
            "        work()\n"
            "    finally:\n"
            "        try:\n"
            "            return 1\n"
            "        finally:\n"
            "            cleanup()\n"
        ),
    ],
)
def test_excludes_returns_outside_direct_finally_statements(code: str) -> None:
    assert review_python(code) == []


def test_nested_finally_blocks_report_their_own_returns_in_line_order() -> None:
    code = (
        "def run():\n"
        "    try:\n"
        "        work()\n"
        "    finally:\n"
        "        try:\n"
        "            cleanup()\n"
        "        finally:\n"
        "            return 1\n"
        "        return 2\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        (RULE_ID, 8),
        (RULE_ID, 9),
    ]


def test_finally_return_expression_is_not_executed(tmp_path: Path) -> None:
    target = tmp_path / "must-not-exist.txt"
    code = (
        "from pathlib import Path\n"
        "def run():\n"
        "    try:\n"
        "        pass\n"
        "    finally:\n"
        f"        return Path({str(target)!r}).touch()\n"
        "run()\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 6)]
    assert not target.exists()
