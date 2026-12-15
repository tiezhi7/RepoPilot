"""验证直接把 f-string 写在 raise from 后的静态审查规则。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_RAISE_CAUSE_FSTRING"
MESSAGE = "raise from 的异常原因不能使用 f-string，请使用异常类、异常实例或 None。"


@pytest.mark.parametrize(
    ("code", "line"),
    [
        pytest.param('raise ValueError() from f"cause: {value}"\n', 1, id="interpolated"),
        pytest.param(
            'prepare()\nraise ValueError() from (\n    f"cause: {value}"\n)\n',
            3,
            id="multi-line",
        ),
        pytest.param('raise ValueError() from f"cause"\n', 1, id="no-interpolation"),
        pytest.param('raise ValueError() from "cause: " f"{value}"\n', 1, id="adjacent-strings"),
        pytest.param(
            'try:\n    work()\nexcept LookupError:\n    raise ValueError from f"cause: {value}"\n',
            4,
            id="in-handler",
        ),
    ],
)
def test_reports_cause_fstring_at_expression_line(code: str, line: int) -> None:
    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": line, "message": MESSAGE}
    ]


@pytest.mark.parametrize(
    "code",
    [
        "raise ValueError() from None\n",
        "raise ValueError() from LookupError\n",
        'raise ValueError() from LookupError(f"cause: {value}")\n',
        'cause = f"cause: {value}"\nraise ValueError() from cause\n',
        "raise ValueError()\n",
        "try:\n    work()\nexcept LookupError:\n    raise\n",
    ],
)
def test_checks_only_the_direct_cause_expression(code: str) -> None:
    assert review_python(code) == []


@pytest.mark.parametrize(
    ("cause", "line"),
    [
        pytest.param('f"cause: {value}"', 2, id="same-line"),
        pytest.param('(\n    f"cause: {value}"\n)', 3, id="separate-lines"),
    ],
)
def test_reports_raised_and_cause_fstrings_separately(cause: str, line: int) -> None:
    code = f'raise ValueError() from "plain cause"\nraise f"raised: {{value}}" from {cause}\n'

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        ("PY_RAISE_CAUSE_LITERAL", 1),
        ("PY_RAISE_FSTRING", 2),
        (RULE_ID, line),
    ]


def test_cause_fstring_expression_is_not_evaluated(tmp_path: Path) -> None:
    target = tmp_path / "raise-cause-fstring-must-not-run.txt"
    code = (
        "from pathlib import Path\n"
        f"path = Path({str(target)!r})\n"
        'raise ValueError() from f"{path.touch()}"\n'
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 3)]
    assert not target.exists()
