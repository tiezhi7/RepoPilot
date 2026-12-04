"""验证把可确定非空的元组直接用作 assert 条件时会报告警告。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_ASSERT_TUPLE"
MESSAGE = "非空元组作为断言条件时总为真。若要附加错误消息，请写成 assert 条件, 消息。"


@pytest.mark.parametrize(
    "statement",
    [
        'assert (ready, "not ready")\n',
        "assert (False,)\n",
        'assert (\n    ready,\n    "not ready",\n)\n',
        "assert (*items, 0)\n",
        'assert (ready,), "not ready"\n',
    ],
)
def test_reports_guaranteed_nonempty_tuple_at_assert_line(statement: str) -> None:
    assert [issue.model_dump() for issue in review_python("\n" + statement)] == [
        {"rule_id": RULE_ID, "severity": "warning", "line": 2, "message": MESSAGE}
    ]


@pytest.mark.parametrize(
    "code",
    [
        'assert ready, "not ready"\n',
        "assert (ready)\n",
        'assert ready, ("not ready", ready)\n',
        "assert ()\n",
        "assert (*items,)\n",
        "assert (*first, *second)\n",
        "assert ready and (value,)\n",
        "values = (ready,)\nassert values\n",
    ],
)
def test_excludes_other_assert_forms_and_tuples_that_may_be_empty(code: str) -> None:
    assert review_python(code) == []


def test_reports_each_assert_and_keeps_other_rules() -> None:
    code = 'assert (ready, "not ready")\nprint("debug")\nassert (False,)\n'

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        (RULE_ID, 1),
        ("PY_PRINT", 2),
        (RULE_ID, 3),
    ]


def test_does_not_evaluate_tuple_elements(tmp_path: Path) -> None:
    target = tmp_path / "must-not-exist.txt"
    code = f"from pathlib import Path\nassert (Path({str(target)!r}).touch(),)\n"

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 2)]
    assert not target.exists()
