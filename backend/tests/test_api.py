"""验证源码审查 API、规则响应、输入边界及源码不会被执行。"""

from typing import NoReturn

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.reviewer import review_python


@pytest.fixture
def client():
    # TestClient 在进程内调用 API，测试时不需要另开服务器。
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    """健康检查应成功，并明确返回 status=ok。"""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_normal_python_returns_no_issues(client):
    """不触发规则的正常 Python 代码应返回 0 个问题和空列表。"""
    response = client.post("/api/v1/reviews", json={"code": "total = 1 + 2"})

    assert response.status_code == 200
    assert response.json() == {"language": "python", "issue_count": 0, "issues": []}


def test_eval_call_returns_py_eval(client):
    """eval 调用应被识别为 PY_EVAL，而不是在审查时求值。"""
    # 如果错误地执行下面的源码，会出现除零异常；静态审查仍应正常返回。
    response = client.post("/api/v1/reviews", json={"code": "value = eval('1 / 0')"})

    assert response.status_code == 200
    data = response.json()
    assert data["language"] == "python"
    assert data["issue_count"] == len(data["issues"]) == 1
    issue = data["issues"][0]
    assert issue["rule_id"] == "PY_EVAL"
    assert issue["severity"] == "error"
    assert issue["line"] == 1
    assert issue["message"]


def test_print_call_returns_py_print(client):
    """保留已有覆盖：第 2 行的 print 调用应产生一条提示。"""
    response = client.post("/api/v1/reviews", json={"code": "value = 1\nprint(value)"})

    assert response.status_code == 200
    data = response.json()
    assert data["language"] == "python"
    assert data["issue_count"] == len(data["issues"]) == 1
    issue = data["issues"][0]
    assert issue["rule_id"] == "PY_PRINT"
    assert issue["severity"] == "info"
    assert issue["line"] == 2
    assert issue["message"]


def test_bare_except_returns_py_bare_except(client):
    """未指定异常类型的 except: 应产生 PY_BARE_EXCEPT，定位到 except 行。"""
    response = client.post("/api/v1/reviews", json={"code": "try:\n    pass\nexcept:\n    pass"})

    assert response.status_code == 200
    data = response.json()
    assert data["language"] == "python"
    assert data["issue_count"] == len(data["issues"]) == 1
    issue = data["issues"][0]
    assert issue["rule_id"] == "PY_BARE_EXCEPT"
    assert issue["severity"] == "warning"
    assert issue["line"] == 3
    assert issue["message"]


@pytest.mark.parametrize(
    "code",
    [
        "# eval('1 + 1')\ntext = 'print(123)'",
        "try:\n    pass\nexcept ValueError:\n    pass",
        "printer('hello')\nre_evaluate('1 + 1')",
        "logger.print('hello')\nengine.eval('1 + 1')",
        " \n",
    ],
)
def test_code_without_matching_rules(client, code):
    """注释、字符串、指定类型的 except 及其他不匹配的结构应不触发规则。"""
    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {"language": "python", "issue_count": 0, "issues": []}


def test_reviewer_sorts_nested_issues_by_line():
    """即使问题位于不同嵌套层级，返回结果也应按源码行号排序。"""
    # 嵌套函数里的 print 比顶层 eval 更早出现，用于验证不能直接依赖遍历顺序。
    code = (
        "def nested():\n"
        "    print('inside')\n"
        "eval('1 + 1')\n"
        "try:\n"
        "    pass\n"
        "except:\n"
        "    pass\n"
        "print('end')\n"
    )

    issues = review_python(code)

    assert [(issue.rule_id, issue.line) for issue in issues] == [
        ("PY_PRINT", 2),
        ("PY_EVAL", 3),
        ("PY_BARE_EXCEPT", 6),
        ("PY_PRINT", 8),
    ]


def test_multiple_issues_on_same_line(client):
    """同一行的多个调用都应保留，问题计数应与列表长度一致。"""
    response = client.post(
        "/api/v1/reviews",
        json={"code": "print(eval('1 + 1')); print('again')"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["issue_count"] == len(data["issues"]) == 3
    assert [issue["line"] for issue in data["issues"]] == [1, 1, 1]
    assert sorted(issue["rule_id"] for issue in data["issues"]) == [
        "PY_EVAL",
        "PY_PRINT",
        "PY_PRINT",
    ]


@pytest.mark.parametrize(
    ("code", "line"),
    [
        ("def broken(:\n    pass", 1),
        ("if True:\nprint(1)", 2),
        ("value = 1\nif :\n    pass", 2),
    ],
)
def test_syntax_error_returns_py_syntax(client, code, line):
    """语法或缩进错误应作为 PY_SYNTAX 返回，而不是让 API 崩溃。"""
    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    data = response.json()
    assert data["issue_count"] == len(data["issues"]) == 1
    issue = data["issues"][0]
    assert issue["rule_id"] == "PY_SYNTAX"
    assert issue["severity"] == "error"
    assert issue["line"] == line
    assert issue["message"].startswith("Python 语法错误：")


@pytest.mark.parametrize("code", ["value = 1\x00", "(" * 300 + "1" + ")" * 300])
def test_unparseable_source_does_not_cause_server_error(client, code):
    """空字符和过深括号导致解析失败时，应返回一条 PY_SYNTAX。"""
    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    data = response.json()
    assert data["issue_count"] == len(data["issues"]) == 1
    assert data["issues"][0]["rule_id"] == "PY_SYNTAX"


def test_invalid_unicode_returns_422(client):
    """非法 Unicode 应返回可读取的 422 响应，并定位到 code 字段。"""
    # 使用原始 JSON 发送无法编码为 UTF-8 的孤立代理字符。
    response = client.post(
        "/api/v1/reviews",
        content=r'{"code":"\ud800"}',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail[0]["loc"] == ["body", "code"]
    assert "input" not in detail[0]


@pytest.mark.parametrize("code", ["x", "#" + "x" * 19_999])
def test_code_length_boundaries_are_accepted(client, code):
    """长度恰好为 1 和 20000 的合法代码都应被接受。"""
    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {"language": "python", "issue_count": 0, "issues": []}


def test_empty_code_returns_422(client):
    """空字符串应被长度校验拒绝，错误位置必须是请求中的 code 字段。"""
    response = client.post("/api/v1/reviews", json={"code": ""})

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any(
        error["loc"] == ["body", "code"] and error["type"] == "string_too_short" for error in errors
    )


@pytest.mark.parametrize(
    "body",
    [
        None,
        {},
        {"code": "x" * 20_001},
        {"code": 123},
        {"code": False},
        {"code": None},
        {"code": []},
        {"code": {}},
        [],
        "print('hello')",
    ],
)
def test_invalid_request_returns_422(client, body):
    """缺字段、类型错误或超过长度上限的请求应返回 422。"""
    response = client.post("/api/v1/reviews", json=body)

    assert response.status_code == 422
    assert response.json()["detail"]


@pytest.mark.parametrize("body", ["", '{"code":'])
def test_missing_or_malformed_json_returns_422(client, body):
    """没有请求体或 JSON 格式不完整时，应拒绝请求并提供错误说明。"""
    response = client.post(
        "/api/v1/reviews",
        content=body,
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert response.json()["detail"]


def test_submitted_code_is_not_executed(client, tmp_path, capsys):
    """提交的写文件、print 和 raise 语句只能被分析，不能产生运行效果。"""
    target = tmp_path / "submitted-code-must-not-create-this.txt"
    code = (
        "from pathlib import Path\n"
        f"Path({str(target)!r}).write_text('unexpected execution')\n"
        "print('submitted-output-must-not-appear')\n"
        "raise RuntimeError('submitted code was executed')\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json()["issue_count"] == 1
    assert response.json()["issues"][0]["rule_id"] == "PY_PRINT"
    assert not target.exists()
    assert "submitted-output-must-not-appear" not in capsys.readouterr().out


def test_code_over_20000_characters_returns_422(client):
    """长度为 20001 的源码应被拒绝，并明确报告 code 字段过长。"""
    # 使用有效的 Python 注释，确保被拒绝的原因是长度，而不是源码语法。
    code = "#" + "x" * 20_000
    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any(
        error["loc"] == ["body", "code"] and error["type"] == "string_too_long" for error in errors
    )


@pytest.mark.parametrize(
    ("code", "error_type"),
    [
        pytest.param("", "string_too_short", id="empty-code"),
        pytest.param("#" + "x" * 20_000, "string_too_long", id="oversized-code"),
    ],
)
def test_invalid_code_is_rejected_before_review(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    code: str,
    error_type: str,
) -> None:
    """长度校验失败应直接返回 422，不进入审查器，也不回显原始输入。"""

    def fail_if_reviewed(_code: str) -> NoReturn:
        pytest.fail("无效长度的 code 不应进入审查器")

    monkeypatch.setattr("app.main.review_python", fail_if_reviewed)

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any(error["loc"] == ["body", "code"] and error["type"] == error_type for error in errors)
    assert all("input" not in error for error in errors)


@pytest.mark.parametrize(
    ("code", "expected_lines"),
    [
        ("def f(items=[]):\n    pass\n", [1]),
        ("async def f(options={}):\n    pass\n", [1]),
        ("f = lambda unique={1}: None\n", [1]),
        ("def f(\n    items=[],\n    *,\n    options={},\n):\n    pass\n", [2, 4]),
        (
            "def f(\n"
            "    items=[item for item in ()],\n"
            "    pairs={key: key for key in ()},\n"
            "    unique={\n"
            "        item for item in ()\n"
            "    },\n"
            "    stream=(item for item in ()),\n"
            "):\n"
            "    pass\n",
            [2, 3, 4],
        ),
    ],
)
def test_mutable_defaults_have_exact_api_response(
    client: TestClient, code: str, expected_lines: list[int]
) -> None:
    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": len(expected_lines),
        "issues": [
            {
                "rule_id": "PY_MUTABLE_DEFAULT",
                "severity": "warning",
                "line": line,
                "message": "可变默认参数可能在多次调用间共享状态；建议使用 None，并在函数内创建新对象。",
            }
            for line in expected_lines
        ],
    }


def test_mutable_default_expression_is_not_executed_by_api(client: TestClient, tmp_path) -> None:
    target = tmp_path / "api-default-must-not-run.txt"
    code = (
        "from pathlib import Path\n"
        f"def f(items=[Path({str(target)!r}).write_text('unexpected', encoding='utf-8')]):\n"
        "    pass\n"
        "raise RuntimeError('submitted code must not run')\n"
    )
    assert not target.exists()

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_MUTABLE_DEFAULT",
                "severity": "warning",
                "line": 2,
                "message": "可变默认参数可能在多次调用间共享状态；建议使用 None，并在函数内创建新对象。",
            }
        ],
    }
    assert not target.exists()


def test_openapi_review_issue_exposes_new_and_existing_rule_ids(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    issue = response.json()["components"]["schemas"]["ReviewIssue"]
    assert (
        set(issue["properties"])
        == set(issue["required"])
        == {
            "rule_id",
            "severity",
            "line",
            "message",
        }
    )
    assert set(issue["properties"]["rule_id"]["enum"]) == {
        "PY_EVAL",
        "PY_PRINT",
        "PY_BARE_EXCEPT",
        "PY_SYNTAX",
        "PY_MUTABLE_DEFAULT",
        "PY_BROAD_EXCEPT_PASS",
        "PY_LITERAL_IDENTITY",
        "PY_DUPLICATE_DICT_STRING_KEY",
        "PY_FINALLY_RETURN",
        "PY_FINALLY_LOOP_CONTROL",
        "PY_EXCEPT_BOOLEAN_OPERATOR",
        "PY_ASSERT_TUPLE",
        "PY_RAISE_LITERAL",
        "PY_RAISE_FSTRING",
        "PY_RAISE_CONTAINER_LITERAL",
        "PY_RAISE_GENERATOR_EXPRESSION",
        "PY_RAISE_CAUSE_LITERAL",
        "PY_RAISE_CAUSE_FSTRING",
        "PY_RAISE_CAUSE_CONTAINER_LITERAL",
        "PY_RAISE_CAUSE_GENERATOR_EXPRESSION",
        "PY_EXCEPT_LITERAL",
        "PY_EXCEPT_FSTRING",
        "PY_EXCEPT_CONTAINER_LITERAL",
        "PY_EXCEPT_GENERATOR_EXPRESSION",
    }


@pytest.mark.parametrize(
    ("code", "expected_line"),
    [
        ("try:\n    work()\nexcept Exception:\n    pass\n", 3),
        ("try:\n    work()\nexcept BaseException:\n    pass\n", 3),
        ("try:\n    work()\nexcept* Exception:\n    pass\n", 3),
        ("try:\n    work()\nexcept* BaseException:\n    pass\n", 3),
        ("try:\n    work()\nexcept (\n    Exception\n):\n    pass\n", 3),
        ("async def f():\n    try:\n        work()\n    except Exception:\n        pass\n", 4),
    ],
)
def test_broad_except_pass_has_exact_api_response(
    client: TestClient, code: str, expected_line: int
) -> None:
    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_BROAD_EXCEPT_PASS",
                "severity": "warning",
                "line": expected_line,
                "message": "广泛捕获异常后直接忽略，可能掩盖错误；请确认是否需要处理或重新抛出异常。",
            }
        ],
    }


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_broad_except_tuple_warns_once_per_handler_and_preserves_issue_order(
    client: TestClient, handler: str
) -> None:
    code = (
        "try:\n"
        "    work()\n"
        f"{handler} (ValueError, TypeError):\n"
        "    pass\n"
        f"{handler} (\n"
        "    OSError, Exception, Exception,\n"
        ") as caught:\n"
        "    pass\n"
        f"{handler} (BaseException, None):\n"
        "    pass\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    warning = {
        "rule_id": "PY_BROAD_EXCEPT_PASS",
        "severity": "warning",
        "message": "广泛捕获异常后直接忽略，可能掩盖错误；请确认是否需要处理或重新抛出异常。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 3,
        "issues": [
            {**warning, "line": 5},
            {**warning, "line": 9},
            {
                "rule_id": "PY_EXCEPT_LITERAL",
                "severity": "error",
                "line": 9,
                "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。",
            },
        ],
    }


def test_broad_except_source_is_not_executed_by_api(client: TestClient, tmp_path) -> None:
    target = tmp_path / "api-broad-except-must-not-run.txt"
    code = (
        "from pathlib import Path\n"
        "try:\n"
        f"    Path({str(target)!r}).write_text('unexpected', encoding='utf-8')\n"
        "except Exception:\n"
        "    pass\n"
        "raise RuntimeError('submitted code must not run')\n"
    )
    assert not target.exists()

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_BROAD_EXCEPT_PASS",
                "severity": "warning",
                "line": 4,
                "message": "广泛捕获异常后直接忽略，可能掩盖错误；请确认是否需要处理或重新抛出异常。",
            }
        ],
    }
    assert not target.exists()


@pytest.mark.parametrize(
    ("code", "lines"),
    [
        ('value is "ready"', [1]),
        ("value is not -1", [1]),
        ('b"ready" is value', [1]),
        ('result = (\n    value\n    is "ready"\n)\n', [2]),
        ("a is b == 1", []),
        ("a == 1 is b", [1]),
        ("a is 1 is b", [1]),
        ("(a is 1) is (b is 2)", [1, 1]),
        ("value is None", []),
        ("value is True", []),
        ("True is 1", [1]),
    ],
)
def test_literal_identity_has_exact_api_response(
    client: TestClient, code: str, lines: list[int]
) -> None:
    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": len(lines),
        "issues": [
            {
                "rule_id": "PY_LITERAL_IDENTITY",
                "severity": "warning",
                "line": line,
                "message": "使用 is / is not 比较字面量可能产生非预期结果；请确认是否应使用 == / !=。",
            }
            for line in lines
        ],
    }


def test_literal_identity_source_is_not_executed_by_api(client: TestClient, tmp_path) -> None:
    target = tmp_path / "api-literal-identity-must-not-run.txt"
    code = (
        "from pathlib import Path\n"
        f"Path({str(target)!r}).write_text('unexpected', encoding='utf-8')\n"
        "result = value is 1\n"
        "raise RuntimeError('submitted code must not run')\n"
    )
    assert not target.exists()

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_LITERAL_IDENTITY",
                "severity": "warning",
                "line": 3,
                "message": "使用 is / is not 比较字面量可能产生非预期结果；请确认是否应使用 == / !=。",
            }
        ],
    }
    assert not target.exists()


def test_duplicate_dict_string_key_has_exact_api_response(client: TestClient) -> None:
    code = 'settings = {\n    "timeout": 5,\n    "timeout": 30,\n}'

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_DUPLICATE_DICT_STRING_KEY",
                "severity": "warning",
                "line": 3,
                "message": "同一字典中的字符串键重复，后面的值会覆盖前面的值。",
            }
        ],
    }


def test_finally_return_has_exact_api_response(client: TestClient) -> None:
    code = "def get_result():\n    try:\n        return 1\n    finally:\n        return 2\n"

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_FINALLY_RETURN",
                "severity": "warning",
                "line": 5,
                "message": "finally 中的 return 可能覆盖原返回值或抑制异常。",
            }
        ],
    }


def test_finally_loop_control_has_exact_api_response(client: TestClient) -> None:
    code = "for item in items:\n    try:\n        work(item)\n    finally:\n        break\n"

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_FINALLY_LOOP_CONTROL",
                "severity": "warning",
                "line": 5,
                "message": "finally 中的 break 或 continue 可能让异常无法继续向外传播。",
            }
        ],
    }


def test_except_boolean_operator_has_exact_api_response(client: TestClient) -> None:
    code = "try:\n    work()\nexcept ValueError or TypeError:\n    recover()\n"

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_EXCEPT_BOOLEAN_OPERATOR",
                "severity": "warning",
                "line": 3,
                "message": "异常类型中的布尔表达式会先求值。若要捕获多个异常类型，请使用元组。",
            }
        ],
    }


def test_assert_tuple_has_exact_api_response(client: TestClient) -> None:
    code = 'def verify():\n    setup()\n    assert (\n        ready,\n        "not ready",\n    )\n'

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_ASSERT_TUPLE",
                "severity": "warning",
                "line": 3,
                "message": "非空元组作为断言条件时总为真。若要附加错误消息，请写成 assert 条件, 消息。",
            }
        ],
    }


def test_raise_literal_has_exact_api_response(client: TestClient) -> None:
    code = 'def fail():\n    raise (\n        "bad input"\n    ) from None\n'

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_RAISE_LITERAL",
                "severity": "error",
                "line": 2,
                "message": 'raise 不能抛出常量字面量，请使用异常类或异常实例，例如 ValueError("错误说明")。',
            }
        ],
    }


def test_signed_raise_numbers_preserve_raise_line_and_issue_order(client: TestClient) -> None:
    code = (
        "def fail():\n"
        "    raise (\n"
        "        -\n"
        "        3j\n"
        "    ) from None\n"
        "raise -1\n"
        'raise +2.5 from "cause"\n'
        "raise ValueError(-1)\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    literal = {
        "rule_id": "PY_RAISE_LITERAL",
        "severity": "error",
        "message": 'raise 不能抛出常量字面量，请使用异常类或异常实例，例如 ValueError("错误说明")。',
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 4,
        "issues": [
            {**literal, "line": 2},
            {**literal, "line": 6},
            {**literal, "line": 7},
            {
                "rule_id": "PY_RAISE_CAUSE_LITERAL",
                "severity": "error",
                "line": 7,
                "message": "raise from 的异常原因必须是异常类、异常实例或 None，不能使用其他常量字面量。",
            },
        ],
    }


def test_raise_container_literal_has_exact_api_response(client: TestClient) -> None:
    code = 'prepare()\nraise (\n    [ValueError("bad input")]\n) from None\n'

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_RAISE_CONTAINER_LITERAL",
                "severity": "error",
                "line": 3,
                "message": "raise 不能直接抛出列表、元组、字典或集合字面量，请使用异常类或异常实例。",
            }
        ],
    }


def test_raised_comprehensions_have_exact_api_response(client: TestClient) -> None:
    code = (
        "raise [error for error in errors]\n"
        "raise {error: error for error in errors}\n"
        "raise (\n"
        "    {\n"
        "        error for error in errors\n"
        "    }\n"
        ") from (\n"
        '    "cause"\n'
        ")\n"
        "raise ValueError([error for error in errors])\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    issue = {
        "rule_id": "PY_RAISE_CONTAINER_LITERAL",
        "severity": "error",
        "message": "raise 不能直接抛出列表、字典或集合推导式，请使用异常类或异常实例。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 4,
        "issues": [
            *({**issue, "line": line} for line in (1, 2, 4)),
            {
                "rule_id": "PY_RAISE_CAUSE_LITERAL",
                "severity": "error",
                "line": 8,
                "message": "raise from 的异常原因必须是异常类、异常实例或 None，不能使用其他常量字面量。",
            },
        ],
    }


def test_raised_generator_expressions_have_exact_api_response(client: TestClient) -> None:
    code = (
        "raise (error for error in errors)\n"
        "raise (\n"
        "    (error for error in errors)\n"
        ") from None\n"
        "raise ValueError(error for error in errors)\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    issue = {
        "rule_id": "PY_RAISE_GENERATOR_EXPRESSION",
        "severity": "error",
        "message": "raise 不能直接抛出生成器表达式，请使用异常类或异常实例。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 2,
        "issues": [{**issue, "line": line} for line in (1, 3)],
    }


def test_raise_cause_literal_has_exact_api_response(client: TestClient) -> None:
    code = 'def fail():\n    raise ValueError() from (\n        "cause"\n    )\n'

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_RAISE_CAUSE_LITERAL",
                "severity": "error",
                "line": 3,
                "message": "raise from 的异常原因必须是异常类、异常实例或 None，不能使用其他常量字面量。",
            }
        ],
    }


def test_signed_raise_causes_preserve_sign_line_and_issue_order(client: TestClient) -> None:
    code = (
        "def fail():\n"
        "    raise ValueError() from (\n"
        "        -\n"
        "        3j\n"
        "    )\n"
        "raise ValueError() from -1\n"
        "raise -2 from +2.5\n"
        "raise ValueError(-1) from None\n"
        "raise RuntimeError() from LookupError(-1)\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    cause_error = {
        "rule_id": "PY_RAISE_CAUSE_LITERAL",
        "severity": "error",
        "message": "raise from 的异常原因必须是异常类、异常实例或 None，不能使用其他常量字面量。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 4,
        "issues": [
            {**cause_error, "line": 3},
            {**cause_error, "line": 6},
            {
                "rule_id": "PY_RAISE_LITERAL",
                "severity": "error",
                "line": 7,
                "message": 'raise 不能抛出常量字面量，请使用异常类或异常实例，例如 ValueError("错误说明")。',
            },
            {**cause_error, "line": 7},
        ],
    }


def test_raise_cause_container_literal_has_exact_api_response(client: TestClient) -> None:
    code = 'prepare()\nraise ValueError() from (\n    {"cause": LookupError()}\n)\n'

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_RAISE_CAUSE_CONTAINER_LITERAL",
                "severity": "error",
                "line": 3,
                "message": "raise from 的异常原因不能使用列表、元组、字典或集合字面量，请使用异常类、异常实例或 None。",
            }
        ],
    }


def test_raise_cause_comprehensions_have_exact_api_response(client: TestClient) -> None:
    code = (
        "raise ValueError() from [cause for cause in causes]\n"
        "raise ValueError() from {name: cause for name, cause in causes}\n"
        "raise [error for error in errors] from (\n"
        "    {\n"
        "        cause for cause in causes\n"
        "    }\n"
        ")\n"
        "raise ValueError() from LookupError([cause for cause in causes])\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    cause_issue = {
        "rule_id": "PY_RAISE_CAUSE_CONTAINER_LITERAL",
        "severity": "error",
        "message": "raise from 的异常原因不能使用列表、字典或集合推导式，请使用异常类、异常实例或 None。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 4,
        "issues": [
            {**cause_issue, "line": 1},
            {**cause_issue, "line": 2},
            {
                "rule_id": "PY_RAISE_CONTAINER_LITERAL",
                "severity": "error",
                "line": 3,
                "message": "raise 不能直接抛出列表、字典或集合推导式，请使用异常类或异常实例。",
            },
            {**cause_issue, "line": 4},
        ],
    }


def test_raise_cause_generator_expressions_have_exact_api_response(client: TestClient) -> None:
    code = (
        "raise ValueError() from (cause for cause in causes)\n"
        "raise (error for error in errors) from (\n"
        "    (cause for cause in causes)\n"
        ")\n"
        "raise ValueError() from LookupError(cause for cause in causes)\n"
        "raise ValueError() from None\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    cause_issue = {
        "rule_id": "PY_RAISE_CAUSE_GENERATOR_EXPRESSION",
        "severity": "error",
        "message": "raise from 的异常原因不能使用生成器表达式，请使用异常类、异常实例或 None。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 3,
        "issues": [
            {**cause_issue, "line": 1},
            {
                "rule_id": "PY_RAISE_GENERATOR_EXPRESSION",
                "severity": "error",
                "line": 2,
                "message": "raise 不能直接抛出生成器表达式，请使用异常类或异常实例。",
            },
            {**cause_issue, "line": 3},
        ],
    }


def test_raised_fstring_has_exact_api_response(client: TestClient) -> None:
    code = (
        'raise f"bad input: {value}"\n'
        'raise (\n    f"bad input" f": {value}"\n) from None\n'
        'raise ValueError(f"bad input: {value}")\n'
        'raise "plain string"\n'
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    fstring_issue = {
        "rule_id": "PY_RAISE_FSTRING",
        "severity": "error",
        "message": "raise 不能直接抛出 f-string，请将字符串作为异常实例的消息。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 3,
        "issues": [
            {**fstring_issue, "line": 1},
            {**fstring_issue, "line": 3},
            {
                "rule_id": "PY_RAISE_LITERAL",
                "severity": "error",
                "line": 6,
                "message": 'raise 不能抛出常量字面量，请使用异常类或异常实例，例如 ValueError("错误说明")。',
            },
        ],
    }


def test_raise_cause_fstring_has_exact_api_response(client: TestClient) -> None:
    code = (
        'prepare()\nraise ValueError() from (\n    f"cause: {value}"\n)\n'
        'raise f"raised: {value}" from f"cause: {value}"\n'
        'raise ValueError() from LookupError(f"cause: {value}")\n'
        "raise ValueError() from None\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    cause_issue = {
        "rule_id": "PY_RAISE_CAUSE_FSTRING",
        "severity": "error",
        "message": "raise from 的异常原因不能使用 f-string，请使用异常类、异常实例或 None。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 3,
        "issues": [
            {**cause_issue, "line": 3},
            {
                "rule_id": "PY_RAISE_FSTRING",
                "severity": "error",
                "line": 5,
                "message": "raise 不能直接抛出 f-string，请将字符串作为异常实例的消息。",
            },
            {**cause_issue, "line": 5},
        ],
    }


def test_except_fstring_has_exact_api_response(client: TestClient) -> None:
    code = (
        'try:\n    work()\nexcept f"kind: {value}" as caught:\n    recover(caught)\n'
        'try:\n    work()\nexcept* (\n    f"kind"\n):\n    recover()\n'
        'except* (ValueError, TypeError):\n    recover(f"kind: {value}")\n'
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    issue = {
        "rule_id": "PY_EXCEPT_FSTRING",
        "severity": "error",
        "message": "except 或 except* 不能使用 f-string 作为异常类型，请使用异常类或异常类元组。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 2,
        "issues": [{**issue, "line": 3}, {**issue, "line": 8}],
    }


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_except_tuple_fstrings_have_exact_api_response(client: TestClient, handler: str) -> None:
    code = (
        "try:\n"
        "    work()\n"
        f"{handler} (\n"
        "    ValueError,\n"
        '    f"first: {value}",\n'
        "    None,\n"
        '    f"second", f"third",\n'
        ") as caught:\n"
        "    recover(caught)\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    fstring_issue = {
        "rule_id": "PY_EXCEPT_FSTRING",
        "severity": "error",
        "message": "except 或 except* 不能使用 f-string 作为异常类型，请使用异常类或异常类元组。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 4,
        "issues": [
            {**fstring_issue, "line": 5},
            {
                "rule_id": "PY_EXCEPT_LITERAL",
                "severity": "error",
                "line": 6,
                "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。",
            },
            {**fstring_issue, "line": 7},
            {**fstring_issue, "line": 7},
        ],
    }


def test_except_literal_has_exact_api_response(client: TestClient) -> None:
    code = "try:\n    work()\nexcept* (\n    None\n):\n    recover()\n"

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_EXCEPT_LITERAL",
                "severity": "error",
                "line": 4,
                "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。",
            }
        ],
    }


def test_except_literal_tuple_has_exact_api_response(client: TestClient) -> None:
    code = (
        'try:\n    work()\nexcept (\n    ValueError,\n    None,\n    "error",\n):\n    recover()\n'
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    issue = {
        "rule_id": "PY_EXCEPT_LITERAL",
        "severity": "error",
        "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 2,
        "issues": [{**issue, "line": 5}, {**issue, "line": 6}],
    }


def test_except_container_literal_has_exact_api_response(client: TestClient) -> None:
    code = "try:\n    work()\nexcept (\n    [ValueError, TypeError]\n):\n    recover()\n"

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_EXCEPT_CONTAINER_LITERAL",
                "severity": "error",
                "line": 4,
                "message": "except 或 except* 不能使用列表、字典或集合字面量作为异常类型。捕获多个异常类时请使用元组。",
            }
        ],
    }


def test_except_comprehensions_have_exact_api_response(client: TestClient) -> None:
    code = (
        "try:\n"
        "    work()\n"
        "except [kind for kind in kinds]:\n"
        "    recover()\n"
        "except {kind: kind for kind in kinds}:\n"
        "    recover()\n"
        "except (\n"
        "    {\n"
        "        kind for kind in kinds\n"
        "    }\n"
        "):\n"
        "    recover()\n"
        "except (ValueError, TypeError):\n"
        "    recover()\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    issue = {
        "rule_id": "PY_EXCEPT_CONTAINER_LITERAL",
        "severity": "error",
        "message": "except 或 except* 不能使用列表、字典或集合推导式作为异常类型。捕获多个异常类时请使用元组。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 3,
        "issues": [{**issue, "line": line} for line in (3, 5, 8)],
    }


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_except_tuple_containers_preserve_mixed_issue_order(
    client: TestClient, handler: str
) -> None:
    code = (
        "try:\n"
        "    work()\n"
        f"{handler} (\n"
        "    ValueError,\n"
        '    [f"nested: {value}"], None, f"direct", {kind for kind in kinds},\n'
        '    {"type": TypeError},\n'
        ") as caught:\n"
        "    recover(caught)\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    literal = {
        "rule_id": "PY_EXCEPT_CONTAINER_LITERAL",
        "severity": "error",
        "message": "except 或 except* 不能使用列表、字典或集合字面量作为异常类型。捕获多个异常类时请使用元组。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 5,
        "issues": [
            {**literal, "line": 5},
            {
                "rule_id": "PY_EXCEPT_LITERAL",
                "severity": "error",
                "line": 5,
                "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。",
            },
            {
                "rule_id": "PY_EXCEPT_FSTRING",
                "severity": "error",
                "line": 5,
                "message": "except 或 except* 不能使用 f-string 作为异常类型，请使用异常类或异常类元组。",
            },
            {
                "rule_id": "PY_EXCEPT_CONTAINER_LITERAL",
                "severity": "error",
                "line": 5,
                "message": "except 或 except* 不能使用列表、字典或集合推导式作为异常类型。捕获多个异常类时请使用元组。",
            },
            {**literal, "line": 6},
        ],
    }


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_except_generator_expression_has_exact_api_response(
    client: TestClient, handler: str
) -> None:
    code = (
        "try:\n"
        "    work()\n"
        f"{handler} (\n"
        "    (kind for kind in kinds)\n"
        ") as caught:\n"
        "    recover(caught)\n"
        f"{handler} (ValueError, TypeError):\n"
        "    recover()\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_EXCEPT_GENERATOR_EXPRESSION",
                "severity": "error",
                "line": 4,
                "message": "except 或 except* 不能使用生成器表达式作为异常类型。捕获多个异常类时请使用元组。",
            }
        ],
    }


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_except_tuple_generators_preserve_mixed_issue_order(
    client: TestClient, handler: str
) -> None:
    code = (
        "try:\n"
        "    work()\n"
        f"{handler} (\n"
        "    ValueError,\n"
        '    None, (a for a in first), f"kind", [(b for b in second)],\n'
        "    (\n"
        "        c for c in third\n"
        "    ),\n"
        ") as caught:\n"
        "    recover(caught)\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    generator = {
        "rule_id": "PY_EXCEPT_GENERATOR_EXPRESSION",
        "severity": "error",
        "message": "except 或 except* 不能使用生成器表达式作为异常类型。捕获多个异常类时请使用元组。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 5,
        "issues": [
            {
                "rule_id": "PY_EXCEPT_LITERAL",
                "severity": "error",
                "line": 5,
                "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。",
            },
            {**generator, "line": 5},
            {
                "rule_id": "PY_EXCEPT_FSTRING",
                "severity": "error",
                "line": 5,
                "message": "except 或 except* 不能使用 f-string 作为异常类型，请使用异常类或异常类元组。",
            },
            {
                "rule_id": "PY_EXCEPT_CONTAINER_LITERAL",
                "severity": "error",
                "line": 5,
                "message": "except 或 except* 不能使用列表、字典或集合字面量作为异常类型。捕获多个异常类时请使用元组。",
            },
            {**generator, "line": 6},
        ],
    }


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_except_tuple_boolean_operators_preserve_mixed_issue_order(
    client: TestClient, handler: str
) -> None:
    code = (
        "try:\n"
        "    work()\n"
        f"{handler} (\n"
        "    ValueError or TypeError, None, KeyError and (OSError or LookupError),\n"
        "    (\n"
        "        FirstError\n"
        "        or SecondError\n"
        "    ),\n"
        ") as caught:\n"
        "    recover(caught)\n"
        f"{handler} (\n"
        "    FallbackError or LastError\n"
        "):\n"
        "    recover()\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    tuple_warning = {
        "rule_id": "PY_EXCEPT_BOOLEAN_OPERATOR",
        "severity": "warning",
        "message": "异常类型元组中的布尔表达式只会返回其中一个值。若要捕获多个异常类型，请用逗号分隔。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 5,
        "issues": [
            {**tuple_warning, "line": 4},
            {
                "rule_id": "PY_EXCEPT_LITERAL",
                "severity": "error",
                "line": 4,
                "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。",
            },
            {**tuple_warning, "line": 4},
            {**tuple_warning, "line": 6},
            {
                "rule_id": "PY_EXCEPT_BOOLEAN_OPERATOR",
                "severity": "warning",
                "line": 11,
                "message": "异常类型中的布尔表达式会先求值。若要捕获多个异常类型，请使用元组。",
            },
        ],
    }


@pytest.mark.parametrize("handler", ["except", "except*"])
def test_signed_except_numbers_preserve_sign_line_and_issue_order(
    client: TestClient, handler: str
) -> None:
    code = (
        "try:\n"
        "    work()\n"
        f"{handler} -1:\n"
        "    recover()\n"
        f"{handler} (\n"
        "    ValueError, +2, KeyError or OSError, -3j,\n"
        "    -\n"
        "    1.5,\n"
        ") as caught:\n"
        "    recover(caught)\n"
    )

    response = client.post("/api/v1/reviews", json={"code": code})

    literal = {
        "rule_id": "PY_EXCEPT_LITERAL",
        "severity": "error",
        "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。",
    }
    assert response.status_code == 200
    assert response.json() == {
        "language": "python",
        "issue_count": 5,
        "issues": [
            {**literal, "line": 3},
            {**literal, "line": 6},
            {
                "rule_id": "PY_EXCEPT_BOOLEAN_OPERATOR",
                "severity": "warning",
                "line": 6,
                "message": "异常类型元组中的布尔表达式只会返回其中一个值。若要捕获多个异常类型，请用逗号分隔。",
            },
            {**literal, "line": 6},
            {**literal, "line": 7},
        ],
    }
