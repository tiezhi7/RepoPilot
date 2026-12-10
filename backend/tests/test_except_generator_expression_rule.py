"""验证 except 和 except* 直接使用生成器表达式时会报告错误。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_EXCEPT_GENERATOR_EXPRESSION"
MESSAGE = "except 或 except* 不能使用生成器表达式作为异常类型。捕获多个异常类时请使用元组。"


@pytest.mark.parametrize("handler", ["except", "except*"])
@pytest.mark.parametrize(
    ("expression", "line"),
    [
        pytest.param("(kind for kind in kinds)", 3, id="single-line"),
        pytest.param("(\n    (kind\n     for kind in kinds)\n)", 4, id="multi-line"),
    ],
)
def test_reports_generator_at_its_opening_line(handler: str, expression: str, line: int) -> None:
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
        "tuple(kind for kind in kinds)",
        "(ValueError, (kind for kind in kinds))",
    ],
)
def test_excludes_other_exception_type_expressions(handler: str, expression: str) -> None:
    code = f"try:\n    work()\n{handler} {expression}:\n    recover()\n"

    assert review_python(code) == []


def test_excludes_generators_outside_the_exception_type() -> None:
    code = (
        "selected = (kind for kind in kinds)\n"
        "try:\n"
        "    work()\n"
        "except ValueError:\n"
        "    recover(kind for kind in kinds)\n"
    )

    assert review_python(code) == []


def test_keeps_generator_and_container_findings_separate() -> None:
    code = (
        "try:\n"
        "    work()\n"
        "except [ValueError]:\n"
        "    recover()\n"
        "except (kind for kind in kinds):\n"
        "    recover()\n"
        "except None:\n"
        "    recover()\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        ("PY_EXCEPT_CONTAINER_LITERAL", 3),
        (RULE_ID, 5),
        ("PY_EXCEPT_LITERAL", 7),
    ]


def test_exception_type_generator_is_not_executed(tmp_path: Path) -> None:
    target = tmp_path / "exception-type-generator-must-not-run.txt"
    touch = f"Path({str(target)!r}).touch()"
    code = (
        "from pathlib import Path\n"
        "try:\n"
        "    raise ValueError\n"
        f"except (kind for kind in [{touch}]):\n"
        "    recover()\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 4)]
    assert not target.exists()
