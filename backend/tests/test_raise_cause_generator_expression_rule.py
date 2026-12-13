"""验证 raise from 直接使用生成器表达式作为原因时会报告错误。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_RAISE_CAUSE_GENERATOR_EXPRESSION"
MESSAGE = "raise from 的异常原因不能使用生成器表达式，请使用异常类、异常实例或 None。"


@pytest.mark.parametrize(
    ("code", "line"),
    [
        pytest.param(
            "raise ValueError() from (cause for cause in causes)\n",
            1,
            id="single-line",
        ),
        pytest.param(
            "raise ValueError() from (\n    (error\n     for error in errors)\n)\n",
            2,
            id="multi-line",
        ),
        pytest.param(
            "raise ValueError from (cause for cause in causes)\n",
            1,
            id="raised-exception-class",
        ),
        pytest.param(
            "try:\n    work()\nexcept LookupError:\n    raise ValueError() from (c for c in causes)\n",
            4,
            id="in-handler",
        ),
    ],
)
def test_reports_cause_generator_at_its_opening_line(code: str, line: int) -> None:
    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": line, "message": MESSAGE}
    ]


@pytest.mark.parametrize(
    "code",
    [
        "raise ValueError()\n",
        "raise ValueError() from None\n",
        "raise ValueError() from LookupError\n",
        "raise ValueError() from LookupError(cause for cause in causes)\n",
        "selected = (cause for cause in causes)\nraise ValueError() from selected\n",
        "try:\n    work()\nexcept ValueError:\n    raise\n",
        "selected = (cause for cause in causes)\n",
    ],
)
def test_excludes_other_cause_expressions_and_positions(code: str) -> None:
    assert review_python(code) == []


@pytest.mark.parametrize(
    ("cause", "line"),
    [
        pytest.param("(cause for cause in causes)", 1, id="same-line"),
        pytest.param("(\n    (cause for cause in causes)\n)", 2, id="separate-lines"),
    ],
)
def test_reports_raised_generator_and_generator_cause_separately(cause: str, line: int) -> None:
    code = f"raise (error for error in errors) from {cause}\n"

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        ("PY_RAISE_GENERATOR_EXPRESSION", 1),
        (RULE_ID, line),
    ]


def test_cause_generator_is_not_executed(tmp_path: Path) -> None:
    target = tmp_path / "cause-generator-must-not-run.txt"
    touch = f"Path({str(target)!r}).touch()"
    code = f"from pathlib import Path\nraise ValueError() from (cause for cause in [{touch}])\n"

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 2)]
    assert not target.exists()
