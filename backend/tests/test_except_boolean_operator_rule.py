"""验证异常捕获类型中的直接布尔表达式。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_EXCEPT_BOOLEAN_OPERATOR"
MESSAGE = "异常类型中的布尔表达式会先求值。若要捕获多个异常类型，请使用元组。"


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


@pytest.mark.parametrize(
    "code",
    [
        "try:\n    work()\nexcept ValueError:\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, TypeError):\n    recover()\n",
        "try:\n    work()\nexcept* (ValueError, TypeError):\n    recover()\n",
        "try:\n    work()\nexcept (ValueError or TypeError, OSError):\n    recover()\n",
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


def test_does_not_evaluate_the_exception_type(tmp_path: Path) -> None:
    target = tmp_path / "must-not-exist.txt"
    code = (
        "from pathlib import Path\n"
        "def configured_exception():\n"
        f"    Path({str(target)!r}).touch()\n"
        "    return ValueError\n"
        "try:\n"
        "    raise TypeError()\n"
        "except configured_exception() or TypeError:\n"
        "    pass\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 7)]
    assert not target.exists()
