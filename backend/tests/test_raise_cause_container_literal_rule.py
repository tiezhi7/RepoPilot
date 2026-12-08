"""验证 raise from 的异常原因直接为容器字面量时会报告错误。"""

import pytest

from app.reviewer import review_python

RULE_ID = "PY_RAISE_CAUSE_CONTAINER_LITERAL"
MESSAGE = (
    "raise from 的异常原因不能使用列表、元组、字典或集合字面量，请使用异常类、异常实例或 None。"
)


@pytest.mark.parametrize(
    "literal",
    [
        "[LookupError()]",
        "[]",
        "(LookupError, TypeError)",
        "()",
        '{"cause": LookupError()}',
        "{}",
        "{LookupError, TypeError}",
        "([LookupError()],)",
    ],
)
def test_reports_container_at_cause_opening_line(literal: str) -> None:
    code = f"prepare()\nraise ValueError() from (\n    {literal}\n)\n"

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": 3, "message": MESSAGE}
    ]


@pytest.mark.parametrize(
    "code",
    [
        "raise ValueError() from None\n",
        "raise ValueError() from LookupError\n",
        'raise ValueError() from LookupError("cause")\n',
        "raise ValueError() from captured_cause\n",
        "raise ValueError()\n",
        "try:\n    work()\nexcept ValueError:\n    raise\n",
        "raise ValueError() from [cause for cause in causes]\n",
        "causes = [LookupError]\n",
    ],
)
def test_excludes_other_cause_expressions_and_positions(code: str) -> None:
    assert review_python(code) == []


def test_reports_thrown_value_and_cause_independently_in_source_order() -> None:
    code = (
        "raise [ValueError()] from [LookupError]\n"
        "raise (\n"
        "    [TypeError()]\n"
        ") from (\n"
        "    {LookupError()}\n"
        ")\n"
        'raise "error" from "cause"\n'
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        ("PY_RAISE_CONTAINER_LITERAL", 1),
        (RULE_ID, 1),
        ("PY_RAISE_CONTAINER_LITERAL", 3),
        (RULE_ID, 5),
        ("PY_RAISE_LITERAL", 7),
        ("PY_RAISE_CAUSE_LITERAL", 7),
    ]
