"""验证 except 和 except* 直接使用 f-string 时会报告错误。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_EXCEPT_FSTRING"
MESSAGE = "except 或 except* 不能使用 f-string 作为异常类型，请使用异常类或异常类元组。"


@pytest.mark.parametrize("handler", ["except", "except*"])
@pytest.mark.parametrize(
    ("expression", "line"),
    [
        pytest.param('f"kind: {value}"', 3, id="interpolated"),
        pytest.param('(\n    f"kind: {value}"\n)', 4, id="multi-line"),
        pytest.param('f"kind"', 3, id="no-interpolation"),
        pytest.param('"kind: " f"{value}"', 3, id="adjacent-strings"),
    ],
)
def test_reports_fstring_at_expression_line(handler: str, expression: str, line: int) -> None:
    code = f"try:\n    work()\n{handler} {expression} as caught:\n    recover(caught)\n"

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": line, "message": MESSAGE}
    ]


@pytest.mark.parametrize("handler", ["except", "except*"])
@pytest.mark.parametrize(
    "expression",
    [
        "ValueError",
        "(ValueError, TypeError)",
        '(ValueError, f"kind: {value}")',
        'resolve_exception_type(f"kind: {value}")',
    ],
)
def test_checks_only_the_direct_exception_type(handler: str, expression: str) -> None:
    code = f"try:\n    work()\n{handler} {expression}:\n    recover()\n"

    assert review_python(code) == []


def test_excludes_fstrings_outside_the_exception_type() -> None:
    code = 'message = f"kind: {value}"\ntry:\n    work()\nexcept ValueError:\n    recover(f"{value}")\n'

    assert review_python(code) == []


def test_keeps_fstring_constant_and_boolean_findings_separate() -> None:
    code = (
        "try:\n"
        "    work()\n"
        "except ValueError or TypeError:\n"
        "    recover()\n"
        'except "kind":\n'
        "    recover()\n"
        'except f"kind: {value}":\n'
        "    recover()\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        ("PY_EXCEPT_BOOLEAN_OPERATOR", 3),
        ("PY_EXCEPT_LITERAL", 5),
        (RULE_ID, 7),
    ]


def test_fstring_exception_type_is_not_evaluated(tmp_path: Path) -> None:
    target = tmp_path / "except-fstring-must-not-run.txt"
    code = (
        f"from pathlib import Path\npath = Path({str(target)!r})\n"
        "try:\n"
        "    raise ValueError\n"
        'except f"{path.touch()}":\n'
        "    recover()\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 5)]
    assert not target.exists()
