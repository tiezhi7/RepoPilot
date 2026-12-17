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


@pytest.mark.parametrize("handler", ["except", "except*"])
@pytest.mark.parametrize(
    ("expression", "message"),
    [
        pytest.param("[TypeError]", MESSAGE, id="list"),
        pytest.param('{"type": TypeError}', MESSAGE, id="dict"),
        pytest.param("{TypeError}", MESSAGE, id="set"),
        pytest.param("[item for item in groups]", COMPREHENSION_MESSAGE, id="list-comp"),
        pytest.param("{key: kind for key, kind in pairs}", COMPREHENSION_MESSAGE, id="dict-comp"),
        pytest.param(
            "{\n        kind for kind in kinds\n    }", COMPREHENSION_MESSAGE, id="set-comp"
        ),
    ],
)
def test_reports_container_tuple_member_at_its_opening_line(
    handler: str, expression: str, message: str
) -> None:
    code = (
        f"try:\n    work()\n{handler} (\n    ValueError,\n    {expression},\n"
        ") as caught:\n    recover(caught)\n"
    )

    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "error", "line": 5, "message": message}
    ]


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_reports_single_member_tuple_once(handler: str) -> None:
    code = f"try:\n    work()\n{handler} ([TypeError],):\n    recover()\n"

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 3)]


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_preserves_order_of_mixed_tuple_members_on_the_same_line(handler: str) -> None:
    code = (
        "try:\n"
        "    work()\n"
        f"{handler} (\n"
        '    [None], f"kind", None, {kind for kind in kinds}, {},\n'
        "    {TypeError},\n"
        "):\n"
        "    recover()\n"
    )

    issues = review_python(code)
    assert [(issue.rule_id, issue.line) for issue in issues] == [
        (RULE_ID, 4),
        ("PY_EXCEPT_FSTRING", 4),
        ("PY_EXCEPT_LITERAL", 4),
        (RULE_ID, 4),
        (RULE_ID, 4),
        (RULE_ID, 5),
    ]
    assert [issue.message for issue in issues if issue.rule_id == RULE_ID] == [
        MESSAGE,
        COMPREHENSION_MESSAGE,
        MESSAGE,
        MESSAGE,
    ]


@pytest.mark.parametrize(
    "code",
    [
        "try:\n    work()\nexcept ValueError:\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, TypeError):\n    recover()\n",
        "try:\n    work()\nexcept* (ValueError, TypeError):\n    recover()\n",
        "try:\n    work()\nexcept configured_error():\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, resolve([TypeError])):\n    recover()\n",
        "try:\n    work()\nexcept* (ValueError, (TypeError, [OSError])):\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, *[kind for kind in kinds]):\n    recover()\n",
        "try:\n    work()\nexcept ValueError:\n    recover([TypeError])\n",
        'errors = {"value": ValueError}\n',
    ],
)
def test_excludes_containers_outside_checked_positions(code: str) -> None:
    assert review_python(code) == []


@pytest.mark.parametrize("in_tuple", [False, True])
def test_exception_type_comprehension_is_not_executed(tmp_path: Path, in_tuple: bool) -> None:
    target = tmp_path / "exception-type-must-not-run.txt"
    write = f"Path({str(target)!r}).write_text('unexpected', encoding='utf-8')"
    expression = f"[{write} for _ in (1,)]"
    if in_tuple:
        expression = f"(TypeError, {expression})"
    code = (
        "from pathlib import Path\n"
        "try:\n"
        "    raise ValueError\n"
        f"except {expression}:\n"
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
