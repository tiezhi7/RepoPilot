"""验证异常类型位置上的列表、字典和集合字面量与推导式。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_EXCEPT_CONTAINER_LITERAL"
MESSAGE = (
    "except 或 except* 不能使用列表、字典或集合字面量作为异常类型。捕获多个异常类时请使用元组。"
)
COMPREHENSION_MESSAGE = (
    "except 或 except* 不能使用列表、字典或集合推导式作为异常类型。捕获多个异常类时请使用元组。"
)


@pytest.mark.parametrize("handler", ["except", "except*"])
@pytest.mark.parametrize(
    "literal",
    ["[ValueError, TypeError]", "[]", "{}", '{"value": ValueError}', "{ValueError, TypeError}"],
)
def test_reports_container_at_its_opening_line(handler: str, literal: str) -> None:
    code = f"try:\n    work()\n{handler} (\n    {literal}\n):\n    recover()\n"

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": 4, "message": MESSAGE}
    ]


@pytest.mark.parametrize("handler", ["except", "except*"])
@pytest.mark.parametrize(
    "expression",
    [
        pytest.param("[kind for kind in kinds]", id="list"),
        pytest.param("{kind: kind for kind in kinds}", id="dict"),
        pytest.param("{\n        kind for kind in kinds\n    }", id="set"),
    ],
)
def test_reports_comprehension_at_its_opening_line(handler: str, expression: str) -> None:
    code = f"try:\n    work()\n{handler} (\n    {expression}\n):\n    recover()\n"

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": 4, "message": COMPREHENSION_MESSAGE}
    ]


@pytest.mark.parametrize(
    "code",
    [
        "try:\n    work()\nexcept ValueError:\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, TypeError):\n    recover()\n",
        "try:\n    work()\nexcept* (ValueError, TypeError):\n    recover()\n",
        "try:\n    work()\nexcept configured_error():\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, [item for item in groups]):\n    recover()\n",
        "try:\n    work()\nexcept* (item for item in groups):\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, [TypeError]):\n    recover()\n",
        "try:\n    work()\nexcept ValueError:\n    recover([TypeError])\n",
        'errors = {"value": ValueError}\n',
    ],
)
def test_excludes_containers_outside_direct_exception_types(code: str) -> None:
    assert review_python(code) == []


def test_exception_type_comprehension_is_not_executed(tmp_path: Path) -> None:
    target = tmp_path / "exception-type-must-not-run.txt"
    write = f"Path({str(target)!r}).write_text('unexpected', encoding='utf-8')"
    code = (
        "from pathlib import Path\n"
        "try:\n"
        "    raise ValueError\n"
        f"except [{write} for _ in (1,)]:\n"
        "    recover()\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 4)]
    assert not target.exists()


def test_reports_container_without_affecting_other_exception_rules() -> None:
    code = (
        "try:\n"
        "    work()\n"
        "except [ValueError]:\n"
        "    recover()\n"
        "except None:\n"
        "    recover()\n"
        "except ValueError or TypeError:\n"
        "    recover()\n"
        "except:\n"
        "    recover()\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        (RULE_ID, 3),
        ("PY_EXCEPT_LITERAL", 5),
        ("PY_EXCEPT_BOOLEAN_OPERATOR", 7),
        ("PY_BARE_EXCEPT", 9),
    ]
