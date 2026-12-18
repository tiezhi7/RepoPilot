"""验证异常类型本身和异常类型元组的直接元素中的布尔表达式。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_EXCEPT_BOOLEAN_OPERATOR"
MESSAGE = "异常类型中的布尔表达式会先求值。若要捕获多个异常类型，请使用元组。"
TUPLE_MESSAGE = "异常类型元组中的布尔表达式只会返回其中一个值。若要捕获多个异常类型，请用逗号分隔。"


@pytest.mark.parametrize(
    "handler",
    [
        "except ValueError or TypeError:\n    recover()\n",
        "except ValueError and TypeError as error:\n    recover(error)\n",
        "except (errors.First or (errors.Second and OSError)):\n    recover()\n",
        "except* ValueError and TypeError:\n    recover()\n",
        "except* (\n    ValueError\n    or TypeError\n):\n    recover()\n",
    ],
)
def test_reports_direct_boolean_operators_at_the_handler_line(handler: str) -> None:
    code = "try:\n    work()\n" + handler

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "warning", "line": 3, "message": MESSAGE}
    ]


@pytest.mark.parametrize("handler", ["except", "except*"])
@pytest.mark.parametrize(
    "expression",
    [
        "(ValueError or TypeError, OSError)",
        "(ValueError and TypeError,)",
        "(OSError, errors.First or (errors.Second and KeyError))",
    ],
)
def test_reports_one_warning_per_boolean_tuple_member(handler: str, expression: str) -> None:
    code = f"try:\n    work()\n{handler} {expression} as caught:\n    recover(caught)\n"

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "warning", "line": 3, "message": TUPLE_MESSAGE}
    ]


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_reports_each_boolean_member_at_its_expression_line(handler: str) -> None:
    code = (
        "try:\n"
        "    work()\n"
        f"{handler} (\n"
        "    (\n"
        "        ValueError\n"
        "        or TypeError\n"
        "    ),\n"
        "    KeyError and LookupError, OSError or RuntimeError,\n"
        "):\n"
        "    recover()\n"
    )

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "warning", "line": line, "message": TUPLE_MESSAGE}
        for line in (5, 8, 8)
    ]


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_keeps_mixed_tuple_findings_in_source_order(handler: str) -> None:
    code = (
        "try:\n"
        "    work()\n"
        f"{handler} (\n"
        '    None, A or B, f"kind", [C or D], E and F, (x for x in kinds),\n'
        "):\n"
        "    recover()\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        ("PY_EXCEPT_LITERAL", 4),
        (RULE_ID, 4),
        ("PY_EXCEPT_FSTRING", 4),
        ("PY_EXCEPT_CONTAINER_LITERAL", 4),
        (RULE_ID, 4),
        ("PY_EXCEPT_GENERATOR_EXPRESSION", 4),
    ]


@pytest.mark.parametrize(
    "code",
    [
        "try:\n    work()\nexcept ValueError:\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, TypeError):\n    recover()\n",
        "try:\n    work()\nexcept* (ValueError, TypeError):\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, (TypeError or OSError, KeyError)):\n    recover()\n",
        "try:\n    work()\nexcept* (ValueError, choose(TypeError and OSError)):\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, *(first or second)):\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, A if ready or enabled else B):\n    recover()\n",
        "try:\n    work()\nexcept ValueError:\n    if ready or enabled:\n        recover()\n",
        "selected = ValueError or TypeError\n",
    ],
)
def test_excludes_boolean_operators_outside_direct_exception_types(code: str) -> None:
    assert review_python(code) == []


def test_reports_each_handler_and_preserves_existing_exception_rules() -> None:
    code = (
        "try:\n"
        "    work()\n"
        "except ValueError or TypeError:\n"
        "    recover()\n"
        "except KeyError and LookupError:\n"
        "    recover()\n"
        "except Exception:\n"
        "    pass\n"
        "except:\n"
        "    recover()\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        (RULE_ID, 3),
        (RULE_ID, 5),
        ("PY_BROAD_EXCEPT_PASS", 7),
        ("PY_BARE_EXCEPT", 9),
    ]


@pytest.mark.parametrize("in_tuple", [False, True])
def test_does_not_evaluate_the_exception_type(tmp_path: Path, in_tuple: bool) -> None:
    target = tmp_path / "must-not-exist.txt"
    expression = "configured_exception() or TypeError"
    if in_tuple:
        expression = f"(OSError, {expression})"
    code = (
        "from pathlib import Path\n"
        "def configured_exception():\n"
        f"    Path({str(target)!r}).touch()\n"
        "    return ValueError\n"
        "try:\n"
        "    raise TypeError()\n"
        f"except {expression}:\n"
        "    pass\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 7)]
    assert not target.exists()
