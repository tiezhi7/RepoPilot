"""验证直接抛出 f-string 的静态审查规则。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_RAISE_FSTRING"
MESSAGE = "raise 不能直接抛出 f-string，请将字符串作为异常实例的消息。"


@pytest.mark.parametrize(
    ("code", "line"),
    [
        pytest.param('raise f"bad input: {value}"\n', 1, id="interpolated"),
        pytest.param('raise (\n    f"bad input: {value}"\n)\n', 2, id="multi-line"),
        pytest.param('raise f"bad input"\n', 1, id="no-interpolation"),
        pytest.param('raise "bad input: " f"{value}"\n', 1, id="adjacent-strings"),
        pytest.param(
            'try:\n    work()\nexcept LookupError:\n    raise f"bad input: {value}" from None\n',
            4,
            id="in-handler",
        ),
    ],
)
def test_reports_fstring_at_expression_line(code: str, line: int) -> None:
    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": line, "message": MESSAGE}
    ]


@pytest.mark.parametrize(
    "code",
    [
        'raise ValueError(f"bad input: {value}")\n',
        'message = f"bad input: {value}"\n',
        'raise ValueError() from f"bad cause: {value}"\n',
        'error = f"bad input: {value}"\nraise error\n',
        "try:\n    work()\nexcept LookupError:\n    raise\n",
    ],
)
def test_checks_only_the_direct_raise_expression(code: str) -> None:
    assert review_python(code) == []


def test_reports_fstring_alongside_existing_raise_rules() -> None:
    code = 'raise "plain string"\nraise f"bad input: {value}" from []\n'

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        ("PY_RAISE_LITERAL", 1),
        (RULE_ID, 2),
        ("PY_RAISE_CAUSE_CONTAINER_LITERAL", 2),
    ]


def test_fstring_expression_is_not_evaluated(tmp_path: Path) -> None:
    target = tmp_path / "raise-fstring-must-not-run.txt"
    code = f'from pathlib import Path\npath = Path({str(target)!r})\nraise f"{{path.touch()}}"\n'

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 3)]
    assert not target.exists()
