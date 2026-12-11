"""验证 raise 直接抛出生成器表达式时会报告错误。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_RAISE_GENERATOR_EXPRESSION"
MESSAGE = "raise 不能直接抛出生成器表达式，请使用异常类或异常实例。"


@pytest.mark.parametrize(
    ("code", "line"),
    [
        pytest.param("raise (error for error in errors)\n", 1, id="single-line"),
        pytest.param(
            "raise (\n    (error\n     for error in errors)\n) from None\n",
            2,
            id="multi-line",
        ),
        pytest.param(
            "raise (error for error in errors) from LookupError()\n",
            1,
            id="exception-cause",
        ),
        pytest.param(
            "try:\n    work()\nexcept LookupError:\n    raise (error for error in errors)\n",
            4,
            id="in-handler",
        ),
    ],
)
def test_reports_generator_at_its_opening_line(code: str, line: int) -> None:
    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": line, "message": MESSAGE}
    ]


@pytest.mark.parametrize(
    "code",
    [
        "raise ValueError\n",
        "try:\n    work()\nexcept ValueError:\n    raise\n",
        "raise ValueError(error for error in errors)\n",
        "raise ValueError() from None\n",
        "raise ValueError() from (error for error in errors)\n",
        "selected = (error for error in errors)\nraise selected\n",
        "selected = (error for error in errors)\n",
    ],
)
def test_excludes_other_expressions_and_positions(code: str) -> None:
    assert review_python(code) == []


def test_keeps_generator_container_and_cause_findings_separate() -> None:
    code = (
        "raise (error for error in errors) from [TypeError()]\nraise [error for error in errors]\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        (RULE_ID, 1),
        ("PY_RAISE_CAUSE_CONTAINER_LITERAL", 1),
        ("PY_RAISE_CONTAINER_LITERAL", 2),
    ]


def test_raised_generator_is_not_executed(tmp_path: Path) -> None:
    target = tmp_path / "raised-generator-must-not-run.txt"
    touch = f"Path({str(target)!r}).touch()"
    code = f"from pathlib import Path\nraise (error for error in [{touch}])\n"

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 2)]
    assert not target.exists()
