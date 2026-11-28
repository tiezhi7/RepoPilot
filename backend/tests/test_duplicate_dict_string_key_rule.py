"""验证重复字典字符串键的匹配范围、报告位置和静态分析行为。"""

from pathlib import Path

import pytest

from app.reviewer import review_python

RULE_ID = "PY_DUPLICATE_DICT_STRING_KEY"
MESSAGE = "同一字典中的字符串键重复，后面的值会覆盖前面的值。"


@pytest.mark.parametrize(
    ("code", "lines"),
    [
        ('settings = {\n    "timeout": 5,\n    "timeout": 30,\n}', [3]),
        ("{'name': 1, \"name\": 1}", [1]),
        (r'{"\u540d": 1, "名": 2}', [1]),
        ('{"na" "me": 1, "name": 2}', [1]),
        ('{"": 1, "": 2}', [1]),
        ('{\n    "a": 1,\n    "b": 2,\n    "a": 3,\n    "a": 4,\n    "b": 5,\n}', [4, 5, 6]),
        ('{"name": 1, **other, "name": 2}', [1]),
        ('{\n    "name": 1,\n    (\n        "na"\n        "me"\n    ): 2,\n}', [4]),
    ],
)
def test_duplicate_string_keys_report_each_later_occurrence(code: str, lines: list[int]) -> None:
    assert [issue.model_dump() for issue in review_python(code)] == [
        {"rule_id": RULE_ID, "severity": "warning", "line": line, "message": MESSAGE}
        for line in lines
    ]


@pytest.mark.parametrize(
    "code",
    [
        "{}",
        '{"Name": 1, "name": 2}',
        r'{"\u00e9": 1, "e\u0301": 2}',
        'name = "x"\n{name: 1, name: 2, "x": 3}',
        '{"name": 1, f"name": 2, "na" + "me": 3}',
        '{1: 1, True: 2, 1.0: 3, b"name": 4, b"name": 5, ("x",): 6, ("x",): 7}',
        '{"name": 1, **{"name": 2}, **other}',
        '{"name": {"name": 1}}',
        '{"name": 1}\n{"name": 2}',
        'dict(name="x")\n{"name": item for item in items}',
    ],
)
def test_distinct_scopes_and_nonliteral_string_keys_are_excluded(code: str) -> None:
    assert review_python(code) == []


def test_nested_dictionaries_report_their_own_repeats_in_line_order() -> None:
    code = (
        "{\n"
        '    "name": {\n'
        '        "name": 1,\n'
        '        "name": 2,\n'
        "    },\n"
        '    "name": 3,\n'
        "}\n"
        "print('done')\n"
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [
        (RULE_ID, 4),
        (RULE_ID, 6),
        ("PY_PRINT", 8),
    ]


def test_dictionary_keys_and_values_are_not_executed(tmp_path: Path) -> None:
    target = tmp_path / "dict-review-must-not-write.txt"
    code = (
        "from pathlib import Path\n"
        f"{{Path({str(target)!r}).write_text('key'): 1,\n"
        '    "name": 2,\n'
        f'    "name": Path({str(target)!r}).write_text("value")}}\n'
    )

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [(RULE_ID, 4)]
    assert not target.exists()


def test_syntax_error_still_returns_only_the_parser_issue() -> None:
    code = '{"name": 1, "name": 2}\nif :\n    pass'

    assert [(issue.rule_id, issue.line) for issue in review_python(code)] == [("PY_SYNTAX", 2)]
