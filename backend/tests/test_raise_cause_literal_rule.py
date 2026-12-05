"""验证 raise 的异常原因直接为非法常量时会报告问题。"""

import pytest

from app.reviewer import review_python

RULE_ID = "PY_RAISE_CAUSE_LITERAL"
MESSAGE = "raise from 的异常原因必须是异常类、异常实例或 None，不能使用其他常量字面量。"


@pytest.mark.parametrize(
    "literal",
    ['"cause"', 'b"cause"', "0", "1.5", "2j", "False", "..."],
)
def test_reports_literal_at_cause_line(literal: str) -> None:
    code = f"raise ValueError() from (\n    {literal}\n)\n"

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": 2, "message": MESSAGE}
    ]


@pytest.mark.parametrize(
    "code",
    [
        "raise ValueError() from None\n",
        "raise ValueError() from LookupError\n",
        'raise ValueError() from LookupError("cause")\n',
        "raise ValueError() from captured_error\n",
        "raise ValueError()\n",
        "try:\n    work()\nexcept ValueError:\n    raise\n",
        "raise ValueError() from -1\n",
        'raise ValueError() from f"cause: {value}"\n',
        'cause = "cause"\n',
    ],
)
def test_excludes_none_missing_causes_and_other_expressions(code: str) -> None:
    assert review_python(code) == []


def test_reports_exception_and_cause_independently() -> None:
    code = 'raise "error" from "cause"\nraise "error" from None\n'

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        ("PY_RAISE_LITERAL", 1),
        (RULE_ID, 1),
        ("PY_RAISE_LITERAL", 2),
    ]
