"""验证 raise 直接抛出容器字面量时会报告错误。"""

import pytest

from app.reviewer import review_python

RULE_ID = "PY_RAISE_CONTAINER_LITERAL"
MESSAGE = "raise 不能直接抛出列表、元组、字典或集合字面量，请使用异常类或异常实例。"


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
    "code",
    [
        "raise ValueError\n",
        'raise (ValueError("bad input"))\n',
        "raise captured_error\n",
        "try:\n    work()\nexcept ValueError:\n    raise\n",
        "raise ValueError([LookupError()]) from None\n",
        "raise ValueError() from LookupError([TypeError()])\n",
        "raise [error for error in errors]\n",
        "errors = [ValueError]\n",
    ],
)
def test_excludes_other_expressions_and_positions(code: str) -> None:
    assert review_python(code) == []


def test_coexists_with_other_raise_rules_and_preserves_line_order() -> None:
    code = (
        'raise "error" from "cause"\n'
        "raise (\n"
        "    [ValueError()]\n"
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
