"""验证直接抛出常量字面量或带符号数字的静态审查规则。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_RAISE_LITERAL"
MESSAGE = 'raise 不能抛出常量字面量，请使用异常类或异常实例，例如 ValueError("错误说明")。'


@pytest.mark.parametrize(
    "literal",
    ['"bad input"', 'b"bad input"', "0", "1.5", "2j", "False", "None", "..."],
)
def test_reports_literal_at_raise_line(literal: str) -> None:
    code = f"\nraise (\n    {literal}\n) from None\n"

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": 2, "message": MESSAGE}
    ]


@pytest.mark.parametrize("literal", ["-1", "+2", "-0", "+0x10", "-1.5", "+2.5", "-2j", "+3j"])
def test_reports_signed_number_as_exception(literal: str) -> None:
    assert [issue.model_dump() for issue in review_python(f"raise {literal}\n")] == [
        {"rule_id": RULE_ID, "severity": "error", "line": 1, "message": MESSAGE}
    ]


def test_signed_number_keeps_raise_line_and_independent_cause_check() -> None:
    code = 'raise (\n    -\n    3j\n) from None\nraise +2 from "cause"\n'

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        (RULE_ID, 1),
        (RULE_ID, 5),
        ("PY_RAISE_CAUSE_LITERAL", 5),
    ]


@pytest.mark.parametrize(
    "code",
    [
        "raise ValueError\n",
        'raise ValueError("bad input") from None\n',
        "try:\n    work()\nexcept ValueError:\n    raise\n",
        "raise captured_error\n",
        "raise captured_error from captured_cause\n",
        "raise -number\n",
        "raise +True\n",
        "raise -False\n",
        "raise --1\n",
        "raise +(-2)\n",
        "raise ~1\n",
        "raise -(1 + 2)\n",
        "raise ValueError(-1)\n",
        'message = "bad input"\n',
    ],
)
def test_excludes_nonconstant_exceptions_and_causes(code: str) -> None:
    assert review_python(code) == []


def test_does_not_evaluate_signed_operand(tmp_path: Path) -> None:
    target = tmp_path / "must-not-exist.txt"
    code = f"from pathlib import Path\nraise -Path({str(target)!r}).touch()\n"

    assert review_python(code) == []
    assert not target.exists()


def test_reports_each_literal_raise_and_keeps_other_rules() -> None:
    code = 'print("debug")\nraise "bad input"\nraise None\n'

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        ("PY_PRINT", 1),
        (RULE_ID, 2),
        (RULE_ID, 3),
    ]
