"""验证 except 和 except* 中的直接常量与异常元组中的直接常量。"""

import pytest

from app.reviewer import review_python

RULE_ID = "PY_EXCEPT_LITERAL"
MESSAGE = "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。"


@pytest.mark.parametrize("handler", ["except", "except*"])
@pytest.mark.parametrize(
    "literal", ['"error"', 'b"error"', "0", "1.5", "2j", "False", "None", "..."]
)
def test_reports_direct_literal_at_its_line(handler: str, literal: str) -> None:
    code = f"try:\n    work()\n{handler} (\n    {literal}\n) as error:\n    recover(error)\n"

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": 4, "message": MESSAGE}
    ]


@pytest.mark.parametrize(
    "code",
    [
        "try:\n    work()\nexcept ValueError:\n    recover()\n",
        "try:\n    work()\nexcept errors.LookupError:\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, TypeError):\n    recover()\n",
        "try:\n    work()\nexcept* (ValueError, TypeError):\n    recover()\n",
        'try:\n    work()\nexcept ((ValueError, "error"), TypeError):\n    recover()\n',
        "try:\n    work()\nexcept ():\n    recover()\n",
        "try:\n    work()\nexcept configured_error():\n    recover()\n",
        "try:\n    work()\nexcept -1:\n    recover()\n",
        'try:\n    work()\nexcept ValueError:\n    recover("error")\n',
        'value = "error"\n',
    ],
)
def test_excludes_values_outside_matching_positions(code: str) -> None:
    assert review_python(code) == []


def test_distinguishes_none_from_bare_except_and_preserves_boolean_rule() -> None:
    code = (
        "try:\n"
        "    work()\n"
        "except None:\n"
        "    recover()\n"
        "except ValueError or TypeError:\n"
        "    recover()\n"
        "except:\n"
        "    recover()\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        (RULE_ID, 3),
        ("PY_EXCEPT_BOOLEAN_OPERATOR", 5),
        ("PY_BARE_EXCEPT", 7),
    ]


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_reports_each_direct_tuple_literal_at_its_line(handler: str) -> None:
    code = (
        "try:\n"
        "    work()\n"
        f"{handler} (\n"
        "    ValueError,\n"
        "    None,\n"
        '    "error",\n'
        "    OSError,\n"
        "):\n"
        "    recover()\n"
    )

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": 5, "message": MESSAGE},
        {"rule_id": RULE_ID, "severity": "error", "line": 6, "message": MESSAGE},
    ]


def test_reports_each_literal_when_tuple_elements_share_a_line() -> None:
    code = 'try:\n    work()\nexcept (None, "error", ValueError):\n    recover()\n'

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        (RULE_ID, 3),
        (RULE_ID, 3),
    ]
