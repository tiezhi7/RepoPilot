"""验证 except 和 except* 中直接使用的 f-string 及异常类型元组的最外层元素。"""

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
        pytest.param('(f"kind",)', 3, id="single-member-tuple"),
        pytest.param('(ValueError, f"kind: {value}")', 3, id="tuple-member"),
        pytest.param('(ValueError, "kind: " f"{value}")', 3, id="tuple-adjacent-strings"),
    ],
)
def test_reports_fstring_at_expression_line(handler: str, expression: str, line: int) -> None:
    code = f"try:\n    work()\n{handler} {expression} as caught:\n    recover(caught)\n"

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": line, "message": MESSAGE}
    ]


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_reports_each_tuple_fstring_at_its_own_line(handler: str) -> None:
    code = (
        "try:\n"
        "    work()\n"
        f"{handler} (\n"
        "    ValueError,\n"
        '    f"first: {value}",\n'
        '    f"second", f"third",\n'
        "):\n"
        "    recover()\n"
    )

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": line, "message": MESSAGE}
        for line in (5, 6, 6)
    ]


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_distinguishes_constants_and_fstrings_in_one_tuple(handler: str) -> None:
    code = (
        "try:\n"
        "    work()\n"
        f"{handler} (\n"
        "    None,\n"
        '    f"kind: {value}",\n'
        '    "error",\n'
        "):\n"
        "    recover()\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        ("PY_EXCEPT_LITERAL", 4),
        (RULE_ID, 5),
        ("PY_EXCEPT_LITERAL", 6),
    ]


@pytest.mark.parametrize("handler", ["except", "except*"])
@pytest.mark.parametrize(
    "expression",
    [
        "ValueError",
        "(ValueError, TypeError)",
        'resolve_exception_type(f"kind: {value}")',
        '(ValueError, resolve_exception_type(f"kind: {value}"))',
        '(ValueError, (TypeError, f"kind: {value}"))',
    ],
)
def test_does_not_descend_into_exception_type_expressions(handler: str, expression: str) -> None:
    code = f"try:\n    work()\n{handler} {expression}:\n    recover()\n"

    assert review_python(code) == []


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_reports_only_the_list_containing_a_nested_fstring(handler: str) -> None:
    code = f'try:\n    work()\n{handler} (ValueError, [f"kind: {{value}}"]):\n    recover()\n'

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        ("PY_EXCEPT_CONTAINER_LITERAL", 3)
    ]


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


@pytest.mark.parametrize("expression", ['f"{path.touch()}"', '(ValueError, f"{path.touch()}")'])
def test_fstring_exception_type_is_not_evaluated(tmp_path: Path, expression: str) -> None:
    target = tmp_path / "except-fstring-must-not-run.txt"
    code = (
        f"from pathlib import Path\npath = Path({str(target)!r})\n"
        "try:\n"
        "    raise ValueError\n"
        f"except {expression}:\n"
        "    recover()\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 5)]
    assert not target.exists()
