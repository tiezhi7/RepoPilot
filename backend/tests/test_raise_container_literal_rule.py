"""验证 raise 直接抛出容器字面量或推导式时会报告错误。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_RAISE_CONTAINER_LITERAL"
MESSAGE = "raise 不能直接抛出列表、元组、字典或集合字面量，请使用异常类或异常实例。"
COMPREHENSION_MESSAGE = "raise 不能直接抛出列表、字典或集合推导式，请使用异常类或异常实例。"


@pytest.mark.parametrize(
    "literal",
    [
        "[ValueError()]",
        "[]",
        "(ValueError, TypeError)",
        "()",
        '{"cause": ValueError()}',
        "{}",
        "{ValueError, TypeError}",
        "([ValueError()],)",
    ],
)
def test_reports_container_at_its_opening_line(literal: str) -> None:
    code = f"\nraise (\n    {literal}\n) from None\n"

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": 3, "message": MESSAGE}
    ]


@pytest.mark.parametrize(
    "expression",
    [
        pytest.param("[error for error in errors]", id="list"),
        pytest.param("{error: error for error in errors}", id="dict"),
        pytest.param("{\n        error for error in errors\n    }", id="set"),
    ],
)
def test_reports_raised_comprehension_at_its_opening_line(expression: str) -> None:
    code = f"\nraise (\n    {expression}\n) from None\n"

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": 3, "message": COMPREHENSION_MESSAGE}
    ]


@pytest.mark.parametrize(
    "code",
    [
        "raise ValueError\n",
        'raise (ValueError("bad input"))\n',
        "raise captured_error\n",
        "try:\n    work()\nexcept ValueError:\n    raise\n",
        "raise ValueError([LookupError()]) from None\n",
        "raise ValueError() from LookupError([TypeError()])\n",
        "raise ValueError([error for error in errors])\n",
        "raise (error for error in errors)\n",
        "raise ValueError() from [error for error in errors]\n",
        "errors = [ValueError]\n",
    ],
)
def test_excludes_other_expressions_and_positions(code: str) -> None:
    assert review_python(code) == []


def test_raised_comprehension_is_not_executed(tmp_path: Path) -> None:
    target = tmp_path / "raised-comprehension-must-not-run.txt"
    write = f"Path({str(target)!r}).write_text('unexpected', encoding='utf-8')"
    code = f"from pathlib import Path\nraise [{write} for _ in (1,)]\n"

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 2)]
    assert not target.exists()


@pytest.mark.parametrize(
    "expression",
    [
        pytest.param("[ValueError()]", id="literal"),
        pytest.param("[error for error in errors]", id="comprehension"),
    ],
)
def test_coexists_with_other_raise_rules_and_preserves_line_order(expression: str) -> None:
    code = (
        'raise "error" from "cause"\n'
        "raise (\n"
        f"    {expression}\n"
        ") from (\n"
        "    0\n"
        ")\n"
        "raise (TypeError,)\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        ("PY_RAISE_LITERAL", 1),
        ("PY_RAISE_CAUSE_LITERAL", 1),
        (RULE_ID, 3),
        ("PY_RAISE_CAUSE_LITERAL", 5),
        (RULE_ID, 7),
    ]
