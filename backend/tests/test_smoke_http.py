"""用本机标准库服务验证真实冒烟脚本子进程，不导入应用或请求 GitHub。"""

import json
import os
import socket
import subprocess
import sys
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "smoke_http.py"
PR_PATH = "/api/v1/github/pull-request"
PR_REQUEST = {"repository_url": "https://github.com/example/repo", "pull_number": 0}
VALID_DETAIL = [{"loc": ["body", "pull_number"], "type": "greater_than_equal", "msg": "编号过小"}]
FILES_PATH = "/api/v1/github/pull-request/files"
FILES_REQUEST = {"repository_url": "https://github.com/example/repo", "pull_number": 1, "page": 0}
VALID_PAGE_DETAIL = [{"loc": ["body", "page"], "type": "value_error", "msg": "页码过小"}]
FILE_REVIEW_PATH = "/api/v1/github/pull-request/file-review"
FILE_REVIEW_REQUEST = {
    "repository_url": "https://github.com/example/repo",
    "pull_number": 1,
    "file_path": "../example.py",
}
VALID_FILE_PATH_DETAIL = [
    {"loc": ["body", "file_path"], "type": "value_error", "msg": "文件路径无效"}
]
BATCH_REVIEW_PATH = "/api/v1/github/pull-request/batch-file-review"
BATCH_REVIEW_REQUEST = {
    "repository_url": "https://github.com/example/repo",
    "pull_number": 1,
    "file_paths": [],
}
VALID_BATCH_PATHS_DETAIL = [
    {"loc": ["body", "file_paths"], "type": "value_error", "msg": "文件路径列表为空"}
]
MUTABLE_DEFAULT_CODE = (
    "def add_item(\n    item, items=[],\n):\n    items.append(item)\n    return items\n"
)
MUTABLE_DEFAULT_REQUEST = {"code": MUTABLE_DEFAULT_CODE}
MUTABLE_DEFAULT_COMPREHENSION_REQUEST = {
    "code": "def collect(\n    *,\n    items={\n        item for item in ()\n    },\n):\n    return items\n"
}
BROAD_EXCEPT_PASS_CODE = "try:\n    process_data()\nexcept (\n    Exception\n):\n    pass\n"
BROAD_EXCEPT_PASS_REQUEST = {"code": BROAD_EXCEPT_PASS_CODE}
BROAD_EXCEPT_TUPLE_REQUEST = {
    "code": (
        "try:\n    work()\nexcept (ValueError, TypeError):\n    pass\n"
        "except (\n    OSError, Exception, Exception,\n) as caught:\n    pass\n"
        "try:\n    work()\nexcept* (BaseException,):\n    pass\n"
        "try:\n    work()\nexcept (OSError, Exception):\n    raise\n"
    )
}
EXCEPT_BOOLEAN_OPERATOR_REQUEST = {
    "code": "try:\n    work()\nexcept (\n    ValueError\n    or TypeError\n):\n    recover()\n"
}
EXCEPT_TUPLE_BOOLEAN_REQUEST = {
    "code": (
        "try:\n    work()\nexcept* (\n    ValueError,\n    TypeError or KeyError,\n"
        "    (\n        AttributeError\n        and OSError\n    ),\n):\n    recover()\n"
    )
}
EXCEPT_LITERAL_REQUEST = {"code": "try:\n    work()\nexcept* (\n    None\n):\n    recover()\n"}
EXCEPT_TUPLE_LITERAL_REQUEST = {
    "code": 'try:\n    work()\nexcept (\n    ValueError,\n    None,\n    "error",\n):\n    recover()\n'
}
EXCEPT_SIGNED_NUMBER_REQUEST = {
    "code": (
        "try:\n    work()\nexcept -1:\n    recover(+4)\n"
        "try:\n    work()\nexcept* (\n    ValueError, +2,\n    -\n    3j,\n):\n    recover()\n"
    )
}
EXCEPT_FSTRING_REQUEST = {
    "code": 'try:\n    work()\nexcept* (\n    f"kind: {value}"\n):\n    recover()\n'
}
EXCEPT_TUPLE_FSTRING_REQUEST = {
    "code": (
        "try:\n    work()\nexcept (\n    ValueError,\n"
        '    f"first: {value}",\n    f"second",\n):\n    recover()\n'
    )
}
EXCEPT_CONTAINER_LITERAL_REQUEST = {
    "code": "try:\n    work()\nexcept (\n    [ValueError, TypeError]\n):\n    recover()\n"
}
EXCEPT_CONTAINER_COMPREHENSION_REQUEST = {
    "code": (
        "try:\n    work()\nexcept* (\n    {\n        kind: kind for kind in kinds\n    }\n):\n    recover()\n"
    )
}
EXCEPT_TUPLE_CONTAINER_REQUEST = {
    "code": (
        "try:\n    work()\nexcept* (\n    ValueError,\n    [TypeError],\n"
        "    {\n        kind for kind in kinds\n    },\n):\n    recover()\n"
    )
}
EXCEPT_GENERATOR_EXPRESSION_REQUEST = {
    "code": (
        "try:\n    work()\nexcept* (\n    (\n"
        "        kind for kind in kinds\n    )\n):\n    recover()\n"
    )
}
EXCEPT_TUPLE_GENERATOR_REQUEST = {
    "code": (
        "try:\n    work()\nexcept (\n    ValueError,\n    (kind for kind in first),\n"
        "    (\n        kind for kind in second\n    ),\n):\n    recover()\n"
    )
}
ASSERT_TUPLE_REQUEST = {"code": 'setup()\nassert (\n    ready,\n    "not ready",\n)\n'}
RAISE_LITERAL_REQUEST = {"code": 'prepare()\nraise (\n    "bad input"\n) from None\n'}
RAISE_SIGNED_NUMBER_REQUEST = {
    "code": (
        "def fail():\n    raise (\n        -\n        3j\n    ) from None\n"
        "raise -1\nraise +2.5\nraise ValueError(-1)\n"
    )
}
RAISE_FSTRING_REQUEST = {"code": 'prepare()\nraise (\n    f"bad input: {value}"\n) from None\n'}
RAISE_CONTAINER_LITERAL_REQUEST = {
    "code": 'prepare()\nraise (\n    [ValueError("bad input")]\n) from None\n'
}
RAISE_CONTAINER_COMPREHENSION_REQUEST = {
    "code": "prepare()\nraise (\n    {\n        error for error in errors\n    }\n) from None\n"
}
RAISE_GENERATOR_EXPRESSION_REQUEST = {
    "code": "prepare()\nraise (\n    (\n        error for error in errors\n    )\n) from None\n"
}
RAISE_CAUSE_LITERAL_REQUEST = {"code": 'prepare()\nraise ValueError() from (\n    "cause"\n)\n'}
RAISE_CAUSE_SIGNED_NUMBER_REQUEST = {
    "code": (
        "def fail():\n    raise ValueError() from (\n        -\n        3j\n    )\n"
        "raise ValueError() from -1\nraise RuntimeError() from +2.5\n"
        "raise ValueError() from None\nraise RuntimeError() from LookupError(-1)\n"
        "raise ValueError() from -number\n"
    )
}
RAISE_CAUSE_FSTRING_REQUEST = {
    "code": 'prepare()\nraise ValueError() from (\n    f"cause: {value}"\n)\n'
}
RAISE_CAUSE_CONTAINER_LITERAL_REQUEST = {
    "code": 'prepare()\nraise ValueError() from (\n    {"cause": LookupError()}\n)\n'
}
RAISE_CAUSE_CONTAINER_COMPREHENSION_REQUEST = {
    "code": (
        "prepare()\nraise ValueError() from (\n    {\n"
        "        name: cause for name, cause in causes\n    }\n)\n"
    )
}
RAISE_CAUSE_GENERATOR_EXPRESSION_REQUEST = {
    "code": "prepare()\nraise ValueError() from (\n    (\n"
    "        cause for cause in causes\n    )\n)\n"
}
LITERAL_IDENTITY_CODE = 'result = (\n    value\n    is "ready"\n)\n'
LITERAL_IDENTITY_REQUEST = {"code": LITERAL_IDENTITY_CODE}
DUPLICATE_DICT_STRING_KEY_REQUEST = {
    "code": 'settings = {\n    "timeout": 5,\n    "timeout": 30,\n}'
}
FINALLY_RETURN_REQUEST = {
    "code": "def get_result():\n    try:\n        return 1\n    finally:\n        return 2\n"
}
FINALLY_LOOP_CONTROL_REQUEST = {
    "code": "for item in items:\n    try:\n        work(item)\n    finally:\n        continue\n"
}
SUCCESS_MESSAGE = "PASS 全部四十六项真实 HTTP 检查"


def mutable_default_response(line: int = 2) -> dict[str, object]:
    return {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_MUTABLE_DEFAULT",
                "severity": "warning",
                "line": line,
                "message": "可变默认参数可能在多次调用间共享状态；建议使用 None，并在函数内创建新对象。",
            }
        ],
    }


def broad_except_pass_response(lines: tuple[int, ...] = (3,)) -> dict[str, object]:
    warning = {
        "rule_id": "PY_BROAD_EXCEPT_PASS",
        "severity": "warning",
        "message": "广泛捕获异常后直接忽略，可能掩盖错误；请确认是否需要处理或重新抛出异常。",
    }
    return {
        "language": "python",
        "issue_count": len(lines),
        "issues": [{**warning, "line": line} for line in lines],
    }


def except_boolean_operator_response() -> dict[str, object]:
    return {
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


def except_tuple_boolean_response(lines: tuple[int, ...] = (5, 7)) -> dict[str, object]:
    warning = {
        "rule_id": "PY_EXCEPT_BOOLEAN_OPERATOR",
        "severity": "warning",
        "message": "异常类型元组中的布尔表达式只会返回其中一个值。若要捕获多个异常类型，请用逗号分隔。",
    }
    return {
        "language": "python",
        "issue_count": len(lines),
        "issues": [{**warning, "line": line} for line in lines],
    }


def except_literal_response(lines: tuple[int, ...] = (4,)) -> dict[str, object]:
    issue = {
        "rule_id": "PY_EXCEPT_LITERAL",
        "severity": "error",
        "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。",
    }
    return {
        "language": "python",
        "issue_count": len(lines),
        "issues": [{**issue, "line": line} for line in lines],
    }


def except_fstring_response(lines: tuple[int, ...] = (4,)) -> dict[str, object]:
    return {
        "language": "python",
        "issue_count": len(lines),
        "issues": [
            {
                "rule_id": "PY_EXCEPT_FSTRING",
                "severity": "error",
                "line": line,
                "message": "except 或 except* 不能使用 f-string 作为异常类型，请使用异常类或异常类元组。",
            }
            for line in lines
        ],
    }


def except_container_response(*findings: tuple[int, str]) -> dict[str, object]:
    return {
        "language": "python",
        "issue_count": len(findings),
        "issues": [
            {
                "rule_id": "PY_EXCEPT_CONTAINER_LITERAL",
                "severity": "error",
                "line": line,
                "message": f"except 或 except* 不能使用列表、字典或集合{expression_kind}作为异常类型。捕获多个异常类时请使用元组。",
            }
            for line, expression_kind in findings
        ],
    }


def except_generator_expression_response(lines: tuple[int, ...] = (4,)) -> dict[str, object]:
    return {
        "language": "python",
        "issue_count": len(lines),
        "issues": [
            {
                "rule_id": "PY_EXCEPT_GENERATOR_EXPRESSION",
                "severity": "error",
                "line": line,
                "message": "except 或 except* 不能使用生成器表达式作为异常类型。捕获多个异常类时请使用元组。",
            }
            for line in lines
        ],
    }


def assert_tuple_response() -> dict[str, object]:
    return {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_ASSERT_TUPLE",
                "severity": "warning",
                "line": 2,
                "message": "非空元组作为断言条件时总为真。若要附加错误消息，请写成 assert 条件, 消息。",
            }
        ],
    }


def raise_literal_response(lines: tuple[int, ...] = (2,)) -> dict[str, object]:
    issue = {
        "rule_id": "PY_RAISE_LITERAL",
        "severity": "error",
        "message": 'raise 不能抛出常量字面量，请使用异常类或异常实例，例如 ValueError("错误说明")。',
    }
    return {
        "language": "python",
        "issue_count": len(lines),
        "issues": [{**issue, "line": line} for line in lines],
    }


def raise_fstring_response() -> dict[str, object]:
    return {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_RAISE_FSTRING",
                "severity": "error",
                "line": 3,
                "message": "raise 不能直接抛出 f-string，请将字符串作为异常实例的消息。",
            }
        ],
    }


def raise_container_response(
    message: str = "raise 不能直接抛出列表、元组、字典或集合字面量，请使用异常类或异常实例。",
) -> dict[str, object]:
    return {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_RAISE_CONTAINER_LITERAL",
                "severity": "error",
                "line": 3,
                "message": message,
            }
        ],
    }


def raise_generator_expression_response() -> dict[str, object]:
    return {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_RAISE_GENERATOR_EXPRESSION",
                "severity": "error",
                "line": 3,
                "message": "raise 不能直接抛出生成器表达式，请使用异常类或异常实例。",
            }
        ],
    }


def raise_cause_literal_response(lines: tuple[int, ...] = (3,)) -> dict[str, object]:
    issue = {
        "rule_id": "PY_RAISE_CAUSE_LITERAL",
        "severity": "error",
        "message": "raise from 的异常原因必须是异常类、异常实例或 None，不能使用其他常量字面量。",
    }
    return {
        "language": "python",
        "issue_count": len(lines),
        "issues": [{**issue, "line": line} for line in lines],
    }


def raise_cause_fstring_response() -> dict[str, object]:
    return {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_RAISE_CAUSE_FSTRING",
                "severity": "error",
                "line": 3,
                "message": "raise from 的异常原因不能使用 f-string，请使用异常类、异常实例或 None。",
            }
        ],
    }


def raise_cause_container_response(
    message: str = "raise from 的异常原因不能使用列表、元组、字典或集合字面量，请使用异常类、异常实例或 None。",
) -> dict[str, object]:
    return {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_RAISE_CAUSE_CONTAINER_LITERAL",
                "severity": "error",
                "line": 3,
                "message": message,
            }
        ],
    }


def raise_cause_generator_expression_response() -> dict[str, object]:
    return {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_RAISE_CAUSE_GENERATOR_EXPRESSION",
                "severity": "error",
                "line": 3,
                "message": "raise from 的异常原因不能使用生成器表达式，请使用异常类、异常实例或 None。",
            }
        ],
    }


def literal_identity_response() -> dict[str, object]:
    return {
        "language": "python",
        "issue_count": 1,
        "issues": [
            {
                "rule_id": "PY_LITERAL_IDENTITY",
                "severity": "warning",
                "line": 2,
                "message": "使用 is / is not 比较字面量可能产生非预期结果；请确认是否应使用 == / !=。",
            }
        ],
    }


def duplicate_dict_string_key_response() -> dict[str, object]:
    return {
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


def finally_return_response() -> dict[str, object]:
    return {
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


def finally_loop_control_response() -> dict[str, object]:
    return {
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


@dataclass
class Scenario:
    pr_method: str | None = "post"
    pr_status: int = 422
    pr_detail: object = field(default_factory=lambda: VALID_DETAIL)
    files_method: str | None = "post"
    files_status: int = 422
    files_detail: object = field(default_factory=lambda: VALID_PAGE_DETAIL)
    file_review_method: str | None = "post"
    file_review_status: int = 422
    file_review_detail: object = field(default_factory=lambda: VALID_FILE_PATH_DETAIL)
    batch_review_method: str | None = "post"
    batch_review_status: int = 422
    batch_review_detail: object = field(default_factory=lambda: VALID_BATCH_PATHS_DETAIL)
    mutable_default_status: int = 200
    mutable_default_body: object = field(default_factory=mutable_default_response)
    mutable_default_comprehension_body: object = field(
        default_factory=lambda: mutable_default_response(line=3)
    )
    broad_except_pass_status: int = 200
    broad_except_pass_body: object = field(default_factory=broad_except_pass_response)
    broad_except_tuple_body: object = field(
        default_factory=lambda: broad_except_pass_response((5, 11))
    )
    except_boolean_operator_body: object = field(default_factory=except_boolean_operator_response)
    except_tuple_boolean_body: object = field(default_factory=except_tuple_boolean_response)
    except_literal_body: object = field(default_factory=except_literal_response)
    except_tuple_literal_body: object = field(
        default_factory=lambda: except_literal_response((5, 6))
    )
    except_signed_number_body: object = field(
        default_factory=lambda: except_literal_response((3, 8, 9))
    )
    except_fstring_body: object = field(default_factory=except_fstring_response)
    except_tuple_fstring_body: object = field(
        default_factory=lambda: except_fstring_response((5, 6))
    )
    except_container_literal_body: object = field(
        default_factory=lambda: except_container_response((4, "字面量"))
    )
    except_container_comprehension_body: object = field(
        default_factory=lambda: except_container_response((4, "推导式"))
    )
    except_tuple_container_body: object = field(
        default_factory=lambda: except_container_response((5, "字面量"), (6, "推导式"))
    )
    except_generator_expression_body: object = field(
        default_factory=except_generator_expression_response
    )
    except_tuple_generator_body: object = field(
        default_factory=lambda: except_generator_expression_response((5, 6))
    )
    assert_tuple_body: object = field(default_factory=assert_tuple_response)
    raise_literal_body: object = field(default_factory=raise_literal_response)
    raise_signed_number_body: object = field(
        default_factory=lambda: raise_literal_response((2, 6, 7))
    )
    raise_fstring_body: object = field(default_factory=raise_fstring_response)
    raise_container_literal_body: object = field(default_factory=raise_container_response)
    raise_container_comprehension_body: object = field(
        default_factory=lambda: raise_container_response(
            "raise 不能直接抛出列表、字典或集合推导式，请使用异常类或异常实例。"
        )
    )
    raise_generator_expression_body: object = field(
        default_factory=raise_generator_expression_response
    )
    raise_cause_literal_body: object = field(default_factory=raise_cause_literal_response)
    raise_cause_signed_number_body: object = field(
        default_factory=lambda: raise_cause_literal_response((3, 6, 7))
    )
    raise_cause_fstring_body: object = field(default_factory=raise_cause_fstring_response)
    raise_cause_container_literal_body: object = field(
        default_factory=raise_cause_container_response
    )
    raise_cause_container_comprehension_body: object = field(
        default_factory=lambda: raise_cause_container_response(
            "raise from 的异常原因不能使用列表、字典或集合推导式，请使用异常类、异常实例或 None。"
        )
    )
    raise_cause_generator_expression_body: object = field(
        default_factory=raise_cause_generator_expression_response
    )
    literal_identity_status: int = 200
    literal_identity_body: object = field(default_factory=literal_identity_response)
    duplicate_dict_string_key_status: int = 200
    duplicate_dict_string_key_body: object = field(
        default_factory=duplicate_dict_string_key_response
    )
    finally_return_body: object = field(default_factory=finally_return_response)
    finally_loop_control_body: object = field(default_factory=finally_loop_control_response)
    extra_route: bool = False
    requests: list[tuple[str, str, object]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def response_for(scenario: Scenario, method: str, path: str, payload: object) -> tuple[int, object]:
    """响应数据独立于生产脚本；源码只用作字符串匹配，不执行或审查。"""
    if method == "GET" and path == "/health":
        return 200, {"status": "ok"}
    if method == "GET" and path == "/docs":
        return 200, b'<!doctype html><div class="swagger-ui">SwaggerUIBundle</div>'
    if method == "GET" and path == "/openapi.json":
        paths = {
            "/health": {"get": {}},
            "/api/v1/reviews": {"post": {}},
            "/api/v1/github/repository": {"post": {}},
            "/api/v1/github/file-review": {"post": {}},
        }
        if scenario.pr_method is not None:
            paths[PR_PATH] = {scenario.pr_method: {}}
        if scenario.files_method is not None:
            paths[FILES_PATH] = {scenario.files_method: {}}
        if scenario.file_review_method is not None:
            paths[FILE_REVIEW_PATH] = {scenario.file_review_method: {}}
        if scenario.batch_review_method is not None:
            paths[BATCH_REVIEW_PATH] = {scenario.batch_review_method: {}}
        if scenario.extra_route:
            paths["/future-route"] = {"get": {}}
        return 200, {"paths": paths}
    if method == "POST" and path == PR_PATH:
        return scenario.pr_status, {"detail": scenario.pr_detail}
    if method == "POST" and path == FILES_PATH:
        return scenario.files_status, {"detail": scenario.files_detail}
    if method == "POST" and path == FILE_REVIEW_PATH:
        return scenario.file_review_status, {"detail": scenario.file_review_detail}
    if method == "POST" and path == BATCH_REVIEW_PATH:
        return scenario.batch_review_status, {"detail": scenario.batch_review_detail}
    if method == "POST" and path == "/api/v1/reviews":
        if payload == MUTABLE_DEFAULT_REQUEST:
            return scenario.mutable_default_status, scenario.mutable_default_body
        if payload == MUTABLE_DEFAULT_COMPREHENSION_REQUEST:
            return 200, scenario.mutable_default_comprehension_body
        if payload == BROAD_EXCEPT_PASS_REQUEST:
            return scenario.broad_except_pass_status, scenario.broad_except_pass_body
        if payload == BROAD_EXCEPT_TUPLE_REQUEST:
            return 200, scenario.broad_except_tuple_body
        if payload == EXCEPT_BOOLEAN_OPERATOR_REQUEST:
            return 200, scenario.except_boolean_operator_body
        if payload == EXCEPT_TUPLE_BOOLEAN_REQUEST:
            return 200, scenario.except_tuple_boolean_body
        if payload == EXCEPT_LITERAL_REQUEST:
            return 200, scenario.except_literal_body
        if payload == EXCEPT_TUPLE_LITERAL_REQUEST:
            return 200, scenario.except_tuple_literal_body
        if payload == EXCEPT_SIGNED_NUMBER_REQUEST:
            return 200, scenario.except_signed_number_body
        if payload == EXCEPT_FSTRING_REQUEST:
            return 200, scenario.except_fstring_body
        if payload == EXCEPT_TUPLE_FSTRING_REQUEST:
            return 200, scenario.except_tuple_fstring_body
        if payload == EXCEPT_CONTAINER_LITERAL_REQUEST:
            return 200, scenario.except_container_literal_body
        if payload == EXCEPT_CONTAINER_COMPREHENSION_REQUEST:
            return 200, scenario.except_container_comprehension_body
        if payload == EXCEPT_TUPLE_CONTAINER_REQUEST:
            return 200, scenario.except_tuple_container_body
        if payload == EXCEPT_GENERATOR_EXPRESSION_REQUEST:
            return 200, scenario.except_generator_expression_body
        if payload == EXCEPT_TUPLE_GENERATOR_REQUEST:
            return 200, scenario.except_tuple_generator_body
        if payload == ASSERT_TUPLE_REQUEST:
            return 200, scenario.assert_tuple_body
        if payload == RAISE_LITERAL_REQUEST:
            return 200, scenario.raise_literal_body
        if payload == RAISE_SIGNED_NUMBER_REQUEST:
            return 200, scenario.raise_signed_number_body
        if payload == RAISE_FSTRING_REQUEST:
            return 200, scenario.raise_fstring_body
        if payload == RAISE_CONTAINER_LITERAL_REQUEST:
            return 200, scenario.raise_container_literal_body
        if payload == RAISE_CONTAINER_COMPREHENSION_REQUEST:
            return 200, scenario.raise_container_comprehension_body
        if payload == RAISE_GENERATOR_EXPRESSION_REQUEST:
            return 200, scenario.raise_generator_expression_body
        if payload == RAISE_CAUSE_LITERAL_REQUEST:
            return 200, scenario.raise_cause_literal_body
        if payload == RAISE_CAUSE_SIGNED_NUMBER_REQUEST:
            return 200, scenario.raise_cause_signed_number_body
        if payload == RAISE_CAUSE_FSTRING_REQUEST:
            return 200, scenario.raise_cause_fstring_body
        if payload == RAISE_CAUSE_CONTAINER_LITERAL_REQUEST:
            return 200, scenario.raise_cause_container_literal_body
        if payload == RAISE_CAUSE_CONTAINER_COMPREHENSION_REQUEST:
            return 200, scenario.raise_cause_container_comprehension_body
        if payload == RAISE_CAUSE_GENERATOR_EXPRESSION_REQUEST:
            return 200, scenario.raise_cause_generator_expression_body
        if payload == LITERAL_IDENTITY_REQUEST:
            return scenario.literal_identity_status, scenario.literal_identity_body
        if payload == DUPLICATE_DICT_STRING_KEY_REQUEST:
            return (
                scenario.duplicate_dict_string_key_status,
                scenario.duplicate_dict_string_key_body,
            )
        if payload == FINALLY_RETURN_REQUEST:
            return 200, scenario.finally_return_body
        if payload == FINALLY_LOOP_CONTROL_REQUEST:
            return 200, scenario.finally_loop_control_body
        if payload == {"code": ""}:
            return 422, {"detail": [{"loc": ["body", "code"], "type": "string_too_short"}]}
        if payload in (
            {"code": "x = 1\n"},
            {"code": 'raise RuntimeError("DAY9_MUST_NOT_EXECUTE")\n'},
        ):
            return 200, {"language": "python", "issue_count": 0, "issues": []}
        if payload == {"code": "print('day9')\n"}:
            return 200, {
                "language": "python",
                "issue_count": 1,
                "issues": [{"rule_id": "PY_PRINT", "severity": "info", "line": 1}],
            }
        if payload == {"code": "def broken(:\n"}:
            return 200, {
                "language": "python",
                "issue_count": 1,
                "issues": [{"rule_id": "PY_SYNTAX", "severity": "error", "line": 1}],
            }
    scenario.errors.append(f"非预期请求：{method} {path} {payload!r}")
    return 500, {"detail": "测试服务收到非预期请求"}


@contextmanager
def local_server(scenario: Scenario) -> Iterator[int]:
    class Handler(BaseHTTPRequestHandler):
        # 与 Uvicorn 一样使用 HTTP/1.1；脚本负责关闭每次连接。
        protocol_version = "HTTP/1.1"
        timeout = 2.0

        def handle_request(self) -> None:
            payload = None
            if self.command == "POST":
                body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                payload = json.loads(body)
            scenario.requests.append((self.command, self.path, payload))
            status, result = response_for(scenario, self.command, self.path, payload)
            data = result if isinstance(result, bytes) else json.dumps(result).encode("utf-8")
            self.send_response(status)
            self.send_header(
                "Content-Type", "text/html" if isinstance(result, bytes) else "application/json"
            )
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            self.handle_request()

        def do_POST(self) -> None:
            self.handle_request()

        def log_message(self, _format: str, *_args: object) -> None:
            pass

    class Server(HTTPServer):
        # 不共享地址，收尾时才能通过重新绑定确认原端口已经释放。
        allow_reuse_address = False

    server = Server(("127.0.0.1", 0), Handler)
    port = server.server_port
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
    thread.start()
    try:
        yield port
    finally:
        # subprocess.run 超时会终止并等待自己创建的子进程；此处仍关闭服务。
        try:
            server.shutdown()
        finally:
            server.server_close()
            thread.join(timeout=5)
        assert not thread.is_alive(), "临时 HTTP 服务线程未退出"
        # 实际重新绑定原端口；失败必须保留，不能将连接超时视为释放证据。
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            if sys.platform == "win32":
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            probe.bind(("127.0.0.1", port))
        assert scenario.errors == []


def run_smoke(
    port: int, tmp_path: Path, *, optimized: bool = False
) -> subprocess.CompletedProcess[str]:
    command = [sys.executable, "-B"]
    if optimized:
        command.append("-O")
    command.extend([str(SCRIPT), "--port", str(port)])
    environment = os.environ.copy()
    environment.update(PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    (tmp_path / "command.json").write_text(json.dumps(command), encoding="utf-8")
    stdout_path = tmp_path / "stdout.txt"
    stderr_path = tmp_path / "stderr.txt"
    # 直接写入临时日志，即使子进程超时也保留当时的诊断输出。
    with (
        stdout_path.open("w", encoding="utf-8") as stdout,
        stderr_path.open("w", encoding="utf-8") as stderr,
    ):
        result = subprocess.run(
            command,
            cwd=tmp_path,
            env=environment,
            stdout=stdout,
            stderr=stderr,
            timeout=20,
            check=False,
        )
    return subprocess.CompletedProcess(
        result.args,
        result.returncode,
        stdout_path.read_text(encoding="utf-8"),
        stderr_path.read_text(encoding="utf-8"),
    )


@pytest.mark.parametrize("extra_route", [False, True], ids=["eight-routes", "allows-future-route"])
def test_forty_six_checks_send_expected_requests(tmp_path: Path, extra_route: bool) -> None:
    scenario = Scenario(extra_route=extra_route)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stderr == ""
    assert "PASS OpenAPI 八个业务路由" in result.stdout
    assert SUCCESS_MESSAGE in result.stdout
    for name in (
        "初始健康检查",
        "Swagger HTML（未加载 CDN）",
        "OpenAPI 八个业务路由",
        "正常源码",
        "print 调用",
        "可变默认参数",
        "可变默认参数推导式",
        "广泛捕获后仅 pass",
        "元组捕获宽泛异常后仅 pass",
        "异常类型中的布尔表达式",
        "异常类型元组含布尔表达式",
        "异常类型为常量字面量",
        "异常类型元组含常量字面量",
        "异常类型中的带符号数字",
        "异常类型为 f-string",
        "异常类型元组含 f-string",
        "异常类型使用容器字面量",
        "异常类型使用容器推导式",
        "异常类型元组含容器",
        "异常类型使用生成器表达式",
        "异常类型元组含生成器表达式",
        "断言条件为元组",
        "抛出常量字面量",
        "抛出带符号数字",
        "抛出 f-string",
        "抛出容器字面量",
        "抛出容器推导式",
        "抛出生成器表达式",
        "异常原因为常量字面量",
        "异常原因为带符号数字",
        "异常原因为 f-string",
        "异常原因为容器字面量",
        "异常原因为容器推导式",
        "异常原因为生成器表达式",
        "字面量身份比较",
        "重复字典字符串键",
        "finally 中直接 return",
        "finally 中直接 continue",
        "非法语法",
        "空 code 验证",
        "源码不执行",
        "PR 编号验证",
        "PR 文件页码验证",
        "PR 文件路径验证",
        "PR 批量文件路径验证",
        "最后健康检查",
    ):
        assert f"PASS {name}" in result.stdout
    assert scenario.requests == [
        ("GET", "/health", None),
        ("GET", "/docs", None),
        ("GET", "/openapi.json", None),
        ("POST", "/api/v1/reviews", {"code": "x = 1\n"}),
        ("POST", "/api/v1/reviews", {"code": "print('day9')\n"}),
        ("POST", "/api/v1/reviews", MUTABLE_DEFAULT_REQUEST),
        ("POST", "/api/v1/reviews", MUTABLE_DEFAULT_COMPREHENSION_REQUEST),
        ("POST", "/api/v1/reviews", BROAD_EXCEPT_PASS_REQUEST),
        ("POST", "/api/v1/reviews", BROAD_EXCEPT_TUPLE_REQUEST),
        ("POST", "/api/v1/reviews", EXCEPT_BOOLEAN_OPERATOR_REQUEST),
        ("POST", "/api/v1/reviews", EXCEPT_TUPLE_BOOLEAN_REQUEST),
        ("POST", "/api/v1/reviews", EXCEPT_LITERAL_REQUEST),
        ("POST", "/api/v1/reviews", EXCEPT_TUPLE_LITERAL_REQUEST),
        ("POST", "/api/v1/reviews", EXCEPT_SIGNED_NUMBER_REQUEST),
        ("POST", "/api/v1/reviews", EXCEPT_FSTRING_REQUEST),
        ("POST", "/api/v1/reviews", EXCEPT_TUPLE_FSTRING_REQUEST),
        ("POST", "/api/v1/reviews", EXCEPT_CONTAINER_LITERAL_REQUEST),
        ("POST", "/api/v1/reviews", EXCEPT_CONTAINER_COMPREHENSION_REQUEST),
        ("POST", "/api/v1/reviews", EXCEPT_TUPLE_CONTAINER_REQUEST),
        ("POST", "/api/v1/reviews", EXCEPT_GENERATOR_EXPRESSION_REQUEST),
        ("POST", "/api/v1/reviews", EXCEPT_TUPLE_GENERATOR_REQUEST),
        ("POST", "/api/v1/reviews", ASSERT_TUPLE_REQUEST),
        ("POST", "/api/v1/reviews", RAISE_LITERAL_REQUEST),
        ("POST", "/api/v1/reviews", RAISE_SIGNED_NUMBER_REQUEST),
        ("POST", "/api/v1/reviews", RAISE_FSTRING_REQUEST),
        ("POST", "/api/v1/reviews", RAISE_CONTAINER_LITERAL_REQUEST),
        ("POST", "/api/v1/reviews", RAISE_CONTAINER_COMPREHENSION_REQUEST),
        ("POST", "/api/v1/reviews", RAISE_GENERATOR_EXPRESSION_REQUEST),
        ("POST", "/api/v1/reviews", RAISE_CAUSE_LITERAL_REQUEST),
        ("POST", "/api/v1/reviews", RAISE_CAUSE_SIGNED_NUMBER_REQUEST),
        ("POST", "/api/v1/reviews", RAISE_CAUSE_FSTRING_REQUEST),
        ("POST", "/api/v1/reviews", RAISE_CAUSE_CONTAINER_LITERAL_REQUEST),
        ("POST", "/api/v1/reviews", RAISE_CAUSE_CONTAINER_COMPREHENSION_REQUEST),
        ("POST", "/api/v1/reviews", RAISE_CAUSE_GENERATOR_EXPRESSION_REQUEST),
        ("POST", "/api/v1/reviews", LITERAL_IDENTITY_REQUEST),
        ("POST", "/api/v1/reviews", DUPLICATE_DICT_STRING_KEY_REQUEST),
        ("POST", "/api/v1/reviews", FINALLY_RETURN_REQUEST),
        ("POST", "/api/v1/reviews", FINALLY_LOOP_CONTROL_REQUEST),
        ("POST", "/api/v1/reviews", {"code": "def broken(:\n"}),
        ("POST", "/api/v1/reviews", {"code": ""}),
        ("POST", "/api/v1/reviews", {"code": 'raise RuntimeError("DAY9_MUST_NOT_EXECUTE")\n'}),
        ("POST", PR_PATH, PR_REQUEST),
        ("POST", FILES_PATH, FILES_REQUEST),
        ("POST", FILE_REVIEW_PATH, FILE_REVIEW_REQUEST),
        ("POST", BATCH_REVIEW_PATH, BATCH_REVIEW_REQUEST),
        ("GET", "/health", None),
    ]
    pr_requests = [payload for method, path, payload in scenario.requests if path == PR_PATH]
    assert len(pr_requests) == 1
    assert type(pr_requests[0]["pull_number"]) is int
    files_requests = [payload for method, path, payload in scenario.requests if path == FILES_PATH]
    assert len(files_requests) == 1
    assert type(files_requests[0]["pull_number"]) is int
    assert type(files_requests[0]["page"]) is int
    file_review_requests = [
        payload for method, path, payload in scenario.requests if path == FILE_REVIEW_PATH
    ]
    assert len(file_review_requests) == 1
    assert type(file_review_requests[0]["pull_number"]) is int
    assert file_review_requests[0]["file_path"] == "../example.py"

    batch_requests = [
        payload for method, path, payload in scenario.requests if path == BATCH_REVIEW_PATH
    ]
    assert len(batch_requests) == 1
    assert type(batch_requests[0]["pull_number"]) is int
    assert type(batch_requests[0]["file_paths"]) is list
    assert batch_requests[0]["file_paths"] == []


@pytest.mark.parametrize("method", [None, "get"], ids=["missing-pr-route", "wrong-pr-method"])
def test_openapi_requires_pr_post(tmp_path: Path, method: str | None) -> None:
    scenario = Scenario(pr_method=method)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert "缺少路由或方法：/api/v1/github/pull-request" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert [path for _, path, _ in scenario.requests] == ["/health", "/docs", "/openapi.json"]


@pytest.mark.parametrize(
    ("status", "detail", "message"),
    [
        pytest.param(404, VALID_DETAIL, "无效 PR 编号应返回 422", id="not-found"),
        pytest.param(500, VALID_DETAIL, "无效 PR 编号应返回 422", id="server-error"),
        pytest.param(422, "错误说明", "detail 应为非空验证错误数组", id="string-detail"),
        pytest.param(422, [], "detail 应为非空验证错误数组", id="empty-detail"),
        pytest.param(
            422, [{"loc": ["body", "repository_url"]}], "验证错误未指向", id="wrong-field"
        ),
        pytest.param(422, [{"loc": ["pull_number"]}], "验证错误未指向", id="missing-body"),
        pytest.param(
            422, [{"loc": ["body", "pull_number", "extra"]}], "验证错误未指向", id="nested-loc"
        ),
        pytest.param(422, ["pull_number"], "验证错误未指向", id="non-object-error"),
    ],
)
def test_bad_pr_validation_fails(tmp_path: Path, status: int, detail: object, message: str) -> None:
    scenario = Scenario(pr_status=status, pr_detail=detail)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert f"PR 编号验证: HTTP {status}" in result.stdout
    assert message in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", PR_PATH, PR_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


def test_optimized_python_still_rejects_wrong_pr_location(tmp_path: Path) -> None:
    scenario = Scenario(pr_detail=[{"loc": ["body", "repository_url"]}])
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert "验证错误未指向 body.pull_number 字段" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", PR_PATH, PR_REQUEST)


@pytest.mark.parametrize("method", [None, "get"], ids=["missing-files-route", "wrong-files-method"])
def test_openapi_requires_files_post(tmp_path: Path, method: str | None) -> None:
    scenario = Scenario(files_method=method)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert f"缺少路由或方法：{FILES_PATH}" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert [path for _, path, _ in scenario.requests] == ["/health", "/docs", "/openapi.json"]


@pytest.mark.parametrize(
    ("status", "detail", "message"),
    [
        pytest.param(200, VALID_PAGE_DETAIL, "无效 PR 文件页码应返回 422", id="unexpected-success"),
        pytest.param(404, VALID_PAGE_DETAIL, "无效 PR 文件页码应返回 422", id="not-found"),
        pytest.param(500, VALID_PAGE_DETAIL, "无效 PR 文件页码应返回 422", id="server-error"),
        pytest.param(503, VALID_PAGE_DETAIL, "无效 PR 文件页码应返回 422", id="rate-limit"),
        pytest.param(422, "错误说明", "detail 应为非空验证错误数组", id="string-detail"),
        pytest.param(422, [], "detail 应为非空验证错误数组", id="empty-detail"),
        pytest.param(422, [{"loc": ["body", "pull_number"]}], "验证错误未指向", id="wrong-field"),
        pytest.param(422, [{"loc": ["page"]}], "验证错误未指向", id="missing-body"),
        pytest.param(422, [{"loc": ["body", "page", "extra"]}], "验证错误未指向", id="nested-loc"),
        pytest.param(422, ["page"], "验证错误未指向", id="non-object-error"),
    ],
)
def test_bad_files_page_validation_fails(
    tmp_path: Path, status: int, detail: object, message: str
) -> None:
    scenario = Scenario(files_status=status, files_detail=detail)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert f"PR 文件页码验证: HTTP {status}" in result.stdout
    assert message in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", FILES_PATH, FILES_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


def test_optimized_python_still_rejects_wrong_page_location(tmp_path: Path) -> None:
    scenario = Scenario(files_detail=[{"loc": ["body", "pull_number"]}])
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert "验证错误未指向 body.page 字段" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", FILES_PATH, FILES_REQUEST)


@pytest.mark.parametrize(
    "method", [None, "get"], ids=["missing-file-review-route", "wrong-file-review-method"]
)
def test_openapi_requires_file_review_post(tmp_path: Path, method: str | None) -> None:
    scenario = Scenario(file_review_method=method)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert f"缺少路由或方法：{FILE_REVIEW_PATH}" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert [path for _, path, _ in scenario.requests] == ["/health", "/docs", "/openapi.json"]


@pytest.mark.parametrize(
    ("status", "detail", "message"),
    [
        pytest.param(
            200, VALID_FILE_PATH_DETAIL, "无效 PR 文件路径应返回 422", id="unexpected-success"
        ),
        pytest.param(404, VALID_FILE_PATH_DETAIL, "无效 PR 文件路径应返回 422", id="not-found"),
        pytest.param(500, VALID_FILE_PATH_DETAIL, "无效 PR 文件路径应返回 422", id="server-error"),
        pytest.param(503, VALID_FILE_PATH_DETAIL, "无效 PR 文件路径应返回 422", id="rate-limit"),
        pytest.param(422, "错误说明", "detail 应为非空验证错误数组", id="string-detail"),
        pytest.param(422, [], "detail 应为非空验证错误数组", id="empty-detail"),
        pytest.param(422, [{"loc": ["body", "pull_number"]}], "验证错误未指向", id="wrong-field"),
        pytest.param(422, [{"loc": ["file_path"]}], "验证错误未指向", id="missing-body"),
        pytest.param(
            422, [{"loc": ["body", "file_path", "extra"]}], "验证错误未指向", id="nested-loc"
        ),
        pytest.param(422, ["file_path"], "验证错误未指向", id="non-object-error"),
    ],
)
def test_bad_file_path_validation_fails(
    tmp_path: Path, status: int, detail: object, message: str
) -> None:
    scenario = Scenario(file_review_status=status, file_review_detail=detail)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert f"PR 文件路径验证: HTTP {status}" in result.stdout
    assert message in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", FILE_REVIEW_PATH, FILE_REVIEW_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("status", "detail", "message"),
    [
        (422, [{"loc": ["body", "pull_number"]}], "验证错误未指向 body.file_path 字段"),
        (200, VALID_FILE_PATH_DETAIL, "无效 PR 文件路径应返回 422"),
    ],
)
def test_optimized_python_still_checks_file_path(
    tmp_path: Path, status: int, detail: object, message: str
) -> None:
    scenario = Scenario(file_review_status=status, file_review_detail=detail)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert message in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", FILE_REVIEW_PATH, FILE_REVIEW_REQUEST)


@pytest.mark.parametrize(
    "method", [None, "get"], ids=["missing-batch-review-route", "wrong-batch-review-method"]
)
def test_openapi_requires_batch_review_post(tmp_path: Path, method: str | None) -> None:
    scenario = Scenario(batch_review_method=method)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert f"缺少路由或方法：{BATCH_REVIEW_PATH}" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert [path for _, path, _ in scenario.requests] == ["/health", "/docs", "/openapi.json"]


@pytest.mark.parametrize(
    ("status", "detail", "message"),
    [
        pytest.param(
            200, VALID_BATCH_PATHS_DETAIL, "空 PR 文件路径列表应返回 422", id="unexpected-success"
        ),
        pytest.param(404, VALID_BATCH_PATHS_DETAIL, "空 PR 文件路径列表应返回 422", id="not-found"),
        pytest.param(
            500, VALID_BATCH_PATHS_DETAIL, "空 PR 文件路径列表应返回 422", id="server-error"
        ),
        pytest.param(
            503, VALID_BATCH_PATHS_DETAIL, "空 PR 文件路径列表应返回 422", id="rate-limit"
        ),
        pytest.param(422, "错误说明", "detail 应为非空验证错误数组", id="string-detail"),
        pytest.param(422, [], "detail 应为非空验证错误数组", id="empty-detail"),
        pytest.param(422, [{"loc": ["body", "pull_number"]}], "验证错误未指向", id="wrong-field"),
        pytest.param(422, [{"loc": ["file_paths"]}], "验证错误未指向", id="missing-body"),
        pytest.param(422, [{"loc": ["body", "file_paths", 0]}], "验证错误未指向", id="nested-loc"),
        pytest.param(422, ["file_paths"], "验证错误未指向", id="non-object-error"),
    ],
)
def test_bad_batch_path_list_validation_fails(
    tmp_path: Path, status: int, detail: object, message: str
) -> None:
    scenario = Scenario(batch_review_status=status, batch_review_detail=detail)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert f"PR 批量文件路径验证: HTTP {status}" in result.stdout
    assert message in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", BATCH_REVIEW_PATH, BATCH_REVIEW_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("status", "detail", "message"),
    [
        (422, [{"loc": ["body", "pull_number"]}], "验证错误未指向 body.file_paths 字段"),
        (200, VALID_BATCH_PATHS_DETAIL, "空 PR 文件路径列表应返回 422"),
    ],
)
def test_optimized_python_still_checks_batch_path_list(
    tmp_path: Path, status: int, detail: object, message: str
) -> None:
    scenario = Scenario(batch_review_status=status, batch_review_detail=detail)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert message in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", BATCH_REVIEW_PATH, BATCH_REVIEW_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


def test_optimized_python_completes_all_forty_six_checks(tmp_path: Path) -> None:
    scenario = Scenario()
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stderr == ""
    assert SUCCESS_MESSAGE in result.stdout
    assert len(scenario.requests) == 46
    assert scenario.requests[-2:] == [
        ("POST", BATCH_REVIEW_PATH, BATCH_REVIEW_REQUEST),
        ("GET", "/health", None),
    ]
    assert ("POST", "/api/v1/reviews", MUTABLE_DEFAULT_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", MUTABLE_DEFAULT_COMPREHENSION_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", BROAD_EXCEPT_PASS_REQUEST) in scenario.requests
    assert scenario.requests[8] == ("POST", "/api/v1/reviews", BROAD_EXCEPT_TUPLE_REQUEST)
    assert ("POST", "/api/v1/reviews", EXCEPT_BOOLEAN_OPERATOR_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", EXCEPT_TUPLE_BOOLEAN_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", EXCEPT_LITERAL_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", EXCEPT_TUPLE_LITERAL_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", EXCEPT_SIGNED_NUMBER_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", EXCEPT_FSTRING_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", EXCEPT_TUPLE_FSTRING_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", EXCEPT_CONTAINER_LITERAL_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", EXCEPT_CONTAINER_COMPREHENSION_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", EXCEPT_TUPLE_CONTAINER_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", EXCEPT_GENERATOR_EXPRESSION_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", EXCEPT_TUPLE_GENERATOR_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", ASSERT_TUPLE_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", RAISE_LITERAL_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", RAISE_SIGNED_NUMBER_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", RAISE_FSTRING_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", RAISE_CONTAINER_LITERAL_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", RAISE_CONTAINER_COMPREHENSION_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", RAISE_GENERATOR_EXPRESSION_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", RAISE_CAUSE_LITERAL_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", RAISE_CAUSE_SIGNED_NUMBER_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", RAISE_CAUSE_FSTRING_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", RAISE_CAUSE_CONTAINER_LITERAL_REQUEST) in scenario.requests
    assert (
        "POST",
        "/api/v1/reviews",
        RAISE_CAUSE_CONTAINER_COMPREHENSION_REQUEST,
    ) in scenario.requests
    assert (
        "POST",
        "/api/v1/reviews",
        RAISE_CAUSE_GENERATOR_EXPRESSION_REQUEST,
    ) in scenario.requests
    assert ("POST", "/api/v1/reviews", LITERAL_IDENTITY_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", DUPLICATE_DICT_STRING_KEY_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", FINALLY_RETURN_REQUEST) in scenario.requests
    assert ("POST", "/api/v1/reviews", FINALLY_LOOP_CONTROL_REQUEST) in scenario.requests


@pytest.mark.parametrize("status", [422, 500])
def test_mutable_default_smoke_rejects_error_status(tmp_path: Path, status: int) -> None:
    scenario = Scenario(mutable_default_status=status)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert "可变默认参数 状态码应为 200" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", MUTABLE_DEFAULT_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"language": "javascript"}, {}, "language 应为 python"),
        ({"issue_count": True}, {}, "数量与列表不一致"),
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({"issue_count": 2, "issues": [{}, {}]}, {}, "应恰好包含一个问题"),
        ({"issues": None}, {}, "issues 应为数组"),
        ({}, {"rule_id": "PY_PRINT"}, "rule_id 不正确"),
        ({}, {"severity": "info"}, "severity 不正确"),
        ({}, {"line": 1}, "行号应为 2"),
        ({}, {"line": True}, "行号必须是正整数"),
        ({}, {"line": "2"}, "行号必须是正整数"),
    ],
)
def test_mutable_default_smoke_rejects_wrong_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = mutable_default_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(mutable_default_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert message in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", MUTABLE_DEFAULT_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [("rule_id", "PY_PRINT", "rule_id 不正确"), ("line", 1, "行号应为 2")],
)
def test_optimized_python_still_checks_mutable_defaults(
    tmp_path: Path, field: str, value: object, message: str
) -> None:
    body = mutable_default_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0][field] = value
    scenario = Scenario(mutable_default_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert message in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", MUTABLE_DEFAULT_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_PRINT"}, "rule_id 不正确"),
        ({}, {"severity": "info"}, "severity 不正确"),
        ({}, {"line": 4}, "行号应为 3"),
    ],
    ids=["missing-warning", "wrong-rule", "wrong-severity", "wrong-line"],
)
def test_optimized_smoke_rejects_wrong_mutable_default_comprehension_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = mutable_default_response(line=3)
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(mutable_default_comprehension_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"可变默认参数推导式 {message}" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == (
        "POST",
        "/api/v1/reviews",
        MUTABLE_DEFAULT_COMPREHENSION_REQUEST,
    )
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize("status", [422, 500])
def test_broad_except_pass_smoke_rejects_error_status(tmp_path: Path, status: int) -> None:
    scenario = Scenario(broad_except_pass_status=status)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert "广泛捕获后仅 pass 状态码应为 200" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", BROAD_EXCEPT_PASS_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"language": "javascript"}, {}, "language 应为 python"),
        ({"issue_count": True}, {}, "数量与列表不一致"),
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({"issue_count": 2, "issues": [{}, {}]}, {}, "应恰好包含一个问题"),
        ({"issues": None}, {}, "issues 应为数组"),
        ({}, {"rule_id": "PY_BARE_EXCEPT"}, "rule_id 不正确"),
        ({}, {"severity": "info"}, "severity 不正确"),
        ({}, {"line": 4}, "行号应为 3"),
        ({}, {"line": 6}, "行号应为 3"),
        ({}, {"line": True}, "行号必须是正整数"),
        ({}, {"line": "3"}, "行号必须是正整数"),
    ],
)
def test_broad_except_pass_smoke_rejects_wrong_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = broad_except_pass_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(broad_except_pass_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert message in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", BROAD_EXCEPT_PASS_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [("rule_id", "PY_BARE_EXCEPT", "rule_id 不正确"), ("line", 4, "行号应为 3")],
)
def test_optimized_python_still_checks_broad_except_pass(
    tmp_path: Path, field: str, value: object, message: str
) -> None:
    body = broad_except_pass_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0][field] = value
    scenario = Scenario(broad_except_pass_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert message in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", BROAD_EXCEPT_PASS_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("lines", "count", "last_issue_changes", "message"),
    [
        pytest.param((), 0, {}, "应恰好包含 2 个问题", id="no-findings"),
        pytest.param((11,), 1, {}, "应恰好包含 2 个问题", id="missing-except"),
        pytest.param((5,), 1, {}, "应恰好包含 2 个问题", id="missing-except-star"),
        pytest.param((5, 5, 11), 3, {}, "应恰好包含 2 个问题", id="duplicate-handler"),
        pytest.param((3, 5, 11), 3, {}, "应恰好包含 2 个问题", id="specific-types"),
        pytest.param((5, 11, 15), 3, {}, "应恰好包含 2 个问题", id="reraised"),
        pytest.param((5, 11), 1, {}, "数量与列表不一致", id="inconsistent-count"),
        pytest.param((5, 11), 2, {"rule_id": "PY_BARE_EXCEPT"}, "rule_id 不正确", id="rule"),
        pytest.param((5, 11), 2, {"severity": "error"}, "severity 不正确", id="severity"),
        pytest.param((6, 11), 2, {}, "行号应为 5", id="name-line"),
        pytest.param((5, 12), 2, {}, "行号应为 11", id="pass-line"),
        pytest.param((11, 5), 2, {}, "行号应为 5", id="wrong-order"),
    ],
)
def test_optimized_smoke_rejects_wrong_broad_except_tuple_result(
    tmp_path: Path,
    lines: tuple[int, ...],
    count: int,
    last_issue_changes: dict[str, object],
    message: str,
) -> None:
    body = broad_except_pass_response(lines)
    body["issue_count"] = count
    if last_issue_changes:
        issues = body["issues"]
        assert isinstance(issues, list) and isinstance(issues[-1], dict)
        issues[-1].update(last_issue_changes)
    scenario = Scenario(broad_except_tuple_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"元组捕获宽泛异常后仅 pass {message}" in result.stderr
    assert "PASS 元组捕获宽泛异常后仅 pass" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert len(scenario.requests) == 9
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", BROAD_EXCEPT_TUPLE_REQUEST)


@pytest.mark.parametrize("status", [422, 500])
def test_literal_identity_smoke_rejects_error_status(tmp_path: Path, status: int) -> None:
    scenario = Scenario(literal_identity_status=status)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert "字面量身份比较 状态码应为 200" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", LITERAL_IDENTITY_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"language": "javascript"}, {}, "language 应为 python"),
        ({"issue_count": True}, {}, "数量与列表不一致"),
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({"issue_count": 2, "issues": [{}, {}]}, {}, "应恰好包含一个问题"),
        ({"issues": None}, {}, "issues 应为数组"),
        ({}, {"rule_id": "PY_BROAD_EXCEPT_PASS"}, "rule_id 不正确"),
        ({}, {"severity": "info"}, "severity 不正确"),
        ({}, {"line": 1}, "行号应为 2"),
        ({}, {"line": 3}, "行号应为 2"),
        ({}, {"line": True}, "行号必须是正整数"),
        ({}, {"line": "2"}, "行号必须是正整数"),
    ],
)
def test_literal_identity_smoke_rejects_wrong_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = literal_identity_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(literal_identity_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert message in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", LITERAL_IDENTITY_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [("rule_id", "PY_BROAD_EXCEPT_PASS", "rule_id 不正确"), ("line", 3, "行号应为 2")],
)
def test_optimized_python_still_checks_literal_identity(
    tmp_path: Path, field: str, value: object, message: str
) -> None:
    body = literal_identity_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0][field] = value
    scenario = Scenario(literal_identity_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert message in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", LITERAL_IDENTITY_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize("status", [422, 500])
def test_duplicate_dict_string_key_smoke_rejects_error_status(tmp_path: Path, status: int) -> None:
    scenario = Scenario(duplicate_dict_string_key_status=status)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert "重复字典字符串键 状态码应为 200" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", DUPLICATE_DICT_STRING_KEY_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": True}, {}, "数量与列表不一致"),
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({"issue_count": 2, "issues": [{}, {}]}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_LITERAL_IDENTITY"}, "rule_id 不正确"),
        ({}, {"severity": "info"}, "severity 不正确"),
        ({}, {"line": 2}, "行号应为 3"),
        ({}, {"line": True}, "行号必须是正整数"),
    ],
)
def test_duplicate_dict_string_key_smoke_rejects_wrong_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = duplicate_dict_string_key_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(duplicate_dict_string_key_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path)

    assert result.returncode == 1
    assert message in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", DUPLICATE_DICT_STRING_KEY_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


def test_optimized_python_still_checks_duplicate_dict_key_line(tmp_path: Path) -> None:
    body = duplicate_dict_string_key_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0]["line"] = 2
    scenario = Scenario(duplicate_dict_string_key_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert "重复字典字符串键 行号应为 3" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", DUPLICATE_DICT_STRING_KEY_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_DUPLICATE_DICT_STRING_KEY"}, "rule_id 不正确"),
        ({}, {"severity": "info"}, "severity 不正确"),
        ({}, {"line": 3}, "行号应为 5"),
    ],
)
@pytest.mark.parametrize("loop_control", [False, True], ids=["return", "continue"])
def test_optimized_smoke_rejects_wrong_finally_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
    loop_control: bool,
) -> None:
    scenario = Scenario()
    if loop_control:
        body = scenario.finally_loop_control_body
        label = "finally 中直接 continue"
        request = FINALLY_LOOP_CONTROL_REQUEST
    else:
        body = scenario.finally_return_body
        label = "finally 中直接 return"
        request = FINALLY_RETURN_REQUEST

    assert isinstance(body, dict)
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"{label} {message}" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", request)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_BROAD_EXCEPT_PASS"}, "rule_id 不正确"),
        ({}, {"severity": "info"}, "severity 不正确"),
        ({}, {"line": 5}, "行号应为 3"),
    ],
)
def test_optimized_smoke_rejects_wrong_except_boolean_operator_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = except_boolean_operator_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(except_boolean_operator_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常类型中的布尔表达式 {message}" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", EXCEPT_BOOLEAN_OPERATOR_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("lines", "count", "second_issue_changes", "message"),
    [
        pytest.param((), 0, {}, "应恰好包含 2 个问题", id="no-findings"),
        pytest.param((5,), 1, {}, "应恰好包含 2 个问题", id="missing-second"),
        pytest.param((5, 7, 7), 3, {}, "应恰好包含 2 个问题", id="extra-finding"),
        pytest.param((5, 7), 1, {}, "数量与列表不一致", id="inconsistent-count"),
        pytest.param(
            (5, 7), 2, {"rule_id": "PY_EXCEPT_LITERAL"}, "rule_id 不正确", id="wrong-rule"
        ),
        pytest.param((5, 7), 2, {"severity": "error"}, "severity 不正确", id="wrong-severity"),
        pytest.param((3, 7), 2, {}, "行号应为 5", id="handler-line"),
        pytest.param((5, 6), 2, {}, "行号应为 7", id="opening-parenthesis"),
        pytest.param((5, 8), 2, {}, "行号应为 7", id="operator-line"),
        pytest.param((7, 5), 2, {}, "行号应为 5", id="reversed-lines"),
    ],
)
def test_optimized_smoke_rejects_wrong_except_tuple_boolean_result(
    tmp_path: Path,
    lines: tuple[int, ...],
    count: int,
    second_issue_changes: dict[str, object],
    message: str,
) -> None:
    body = except_tuple_boolean_response(lines)
    body["issue_count"] = count
    if second_issue_changes:
        issues = body["issues"]
        assert isinstance(issues, list) and isinstance(issues[1], dict)
        issues[1].update(second_issue_changes)
    scenario = Scenario(except_tuple_boolean_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常类型元组含布尔表达式 {message}" in result.stderr
    assert "PASS 异常类型元组含布尔表达式" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert len(scenario.requests) == 11
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", EXCEPT_TUPLE_BOOLEAN_REQUEST)


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_EXCEPT_BOOLEAN_OPERATOR"}, "rule_id 不正确"),
        ({}, {"severity": "info"}, "severity 不正确"),
        ({}, {"line": 3}, "行号应为 2"),
    ],
)
def test_optimized_smoke_rejects_wrong_assert_tuple_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = assert_tuple_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(assert_tuple_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"断言条件为元组 {message}" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", ASSERT_TUPLE_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_SYNTAX"}, "rule_id 不正确"),
        ({}, {"severity": "warning"}, "severity 不正确"),
        ({}, {"line": 3}, "行号应为 2"),
    ],
)
def test_optimized_smoke_rejects_wrong_raise_literal_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = raise_literal_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(raise_literal_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"抛出常量字面量 {message}" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", RAISE_LITERAL_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("lines", "count", "last_issue_changes", "message"),
    [
        pytest.param((), 0, {}, "应恰好包含 3 个问题", id="no-findings"),
        pytest.param((6, 7), 2, {}, "应恰好包含 3 个问题", id="missing-imaginary"),
        pytest.param((2, 7), 2, {}, "应恰好包含 3 个问题", id="missing-integer"),
        pytest.param((2, 6), 2, {}, "应恰好包含 3 个问题", id="missing-float"),
        pytest.param((2, 6, 7, 8), 4, {}, "应恰好包含 3 个问题", id="call-argument"),
        pytest.param((2, 6, 7), 2, {}, "数量与列表不一致", id="inconsistent-count"),
        pytest.param(
            (2, 6, 7), 3, {"rule_id": "PY_RAISE_CAUSE_LITERAL"}, "rule_id 不正确", id="rule"
        ),
        pytest.param((2, 6, 7), 3, {"severity": "warning"}, "severity 不正确", id="severity"),
        pytest.param((3, 6, 7), 3, {}, "行号应为 2", id="sign-line"),
        pytest.param((4, 6, 7), 3, {}, "行号应为 2", id="operand-line"),
        pytest.param((2, 7, 6), 3, {}, "行号应为 6", id="wrong-order"),
    ],
)
def test_optimized_smoke_rejects_wrong_raise_signed_number_result(
    tmp_path: Path,
    lines: tuple[int, ...],
    count: int,
    last_issue_changes: dict[str, object],
    message: str,
) -> None:
    body = raise_literal_response(lines)
    body["issue_count"] = count
    if last_issue_changes:
        issues = body["issues"]
        assert isinstance(issues, list) and isinstance(issues[-1], dict)
        issues[-1].update(last_issue_changes)
    scenario = Scenario(raise_signed_number_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"抛出带符号数字 {message}" in result.stderr
    assert "PASS 抛出带符号数字" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert len(scenario.requests) == 24
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", RAISE_SIGNED_NUMBER_REQUEST)


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_RAISE_LITERAL"}, "rule_id 不正确"),
        ({}, {"severity": "warning"}, "severity 不正确"),
        ({}, {"line": 2}, "行号应为 3"),
    ],
)
@pytest.mark.parametrize("comprehension", [False, True], ids=["literal", "comprehension"])
def test_optimized_smoke_rejects_wrong_raised_container_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
    comprehension: bool,
) -> None:
    scenario = Scenario()
    if comprehension:
        body = scenario.raise_container_comprehension_body
        label = "抛出容器推导式"
        request = RAISE_CONTAINER_COMPREHENSION_REQUEST
    else:
        body = scenario.raise_container_literal_body
        label = "抛出容器字面量"
        request = RAISE_CONTAINER_LITERAL_REQUEST

    assert isinstance(body, dict)
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"{label} {message}" in result.stderr
    assert f"PASS {label}" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", request)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_RAISE_LITERAL"}, "rule_id 不正确"),
        ({}, {"severity": "warning"}, "severity 不正确"),
        ({}, {"line": 2}, "行号应为 3"),
    ],
)
def test_optimized_smoke_rejects_wrong_raise_cause_literal_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = raise_cause_literal_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(raise_cause_literal_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常原因为常量字面量 {message}" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", RAISE_CAUSE_LITERAL_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("lines", "count", "last_issue_changes", "message"),
    [
        pytest.param((), 0, {}, "应恰好包含 3 个问题", id="no-findings"),
        pytest.param((6, 7), 2, {}, "应恰好包含 3 个问题", id="missing-imaginary"),
        pytest.param((3, 7), 2, {}, "应恰好包含 3 个问题", id="missing-integer"),
        pytest.param((3, 6), 2, {}, "应恰好包含 3 个问题", id="missing-float"),
        pytest.param((3, 6, 7, 8), 4, {}, "应恰好包含 3 个问题", id="from-none"),
        pytest.param((3, 6, 7, 9), 4, {}, "应恰好包含 3 个问题", id="call-argument"),
        pytest.param((3, 6, 7, 10), 4, {}, "应恰好包含 3 个问题", id="signed-name"),
        pytest.param((3, 6, 7), 2, {}, "数量与列表不一致", id="inconsistent-count"),
        pytest.param((3, 6, 7), 3, {"rule_id": "PY_RAISE_LITERAL"}, "rule_id 不正确", id="rule"),
        pytest.param((3, 6, 7), 3, {"severity": "warning"}, "severity 不正确", id="severity"),
        pytest.param((2, 6, 7), 3, {}, "行号应为 3", id="raise-line"),
        pytest.param((4, 6, 7), 3, {}, "行号应为 3", id="operand-line"),
        pytest.param((3, 7, 6), 3, {}, "行号应为 6", id="wrong-order"),
    ],
)
def test_optimized_smoke_rejects_wrong_raise_cause_signed_number_result(
    tmp_path: Path,
    lines: tuple[int, ...],
    count: int,
    last_issue_changes: dict[str, object],
    message: str,
) -> None:
    body = raise_cause_literal_response(lines)
    body["issue_count"] = count
    if last_issue_changes:
        issues = body["issues"]
        assert isinstance(issues, list) and isinstance(issues[-1], dict)
        issues[-1].update(last_issue_changes)
    scenario = Scenario(raise_cause_signed_number_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常原因为带符号数字 {message}" in result.stderr
    assert "PASS 异常原因为带符号数字" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert len(scenario.requests) == 30
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", RAISE_CAUSE_SIGNED_NUMBER_REQUEST)


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_RAISE_CAUSE_LITERAL"}, "rule_id 不正确"),
        ({}, {"severity": "warning"}, "severity 不正确"),
        ({}, {"line": 2}, "行号应为 3"),
    ],
)
@pytest.mark.parametrize("comprehension", [False, True], ids=["literal", "comprehension"])
def test_optimized_smoke_rejects_wrong_raise_cause_container_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
    comprehension: bool,
) -> None:
    scenario = Scenario()
    if comprehension:
        body = scenario.raise_cause_container_comprehension_body
        label = "异常原因为容器推导式"
        request = RAISE_CAUSE_CONTAINER_COMPREHENSION_REQUEST
    else:
        body = scenario.raise_cause_container_literal_body
        label = "异常原因为容器字面量"
        request = RAISE_CAUSE_CONTAINER_LITERAL_REQUEST

    assert isinstance(body, dict)
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"{label} {message}" in result.stderr
    assert f"PASS {label}" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", request)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_EXCEPT_BOOLEAN_OPERATOR"}, "rule_id 不正确"),
        ({}, {"severity": "warning"}, "severity 不正确"),
        ({}, {"line": 3}, "行号应为 4"),
    ],
)
def test_optimized_smoke_rejects_wrong_except_literal_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = except_literal_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(except_literal_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常类型为常量字面量 {message}" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", EXCEPT_LITERAL_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("lines", "last_issue_changes", "message"),
    [
        ((5,), {}, "应恰好包含 2 个问题"),
        ((5, 6), {"rule_id": "PY_EXCEPT_BOOLEAN_OPERATOR"}, "rule_id 不正确"),
        ((5, 6), {"severity": "warning"}, "severity 不正确"),
        ((5, 7), {}, "行号应为 6"),
        ((6, 5), {}, "行号应为 5"),
    ],
)
def test_optimized_smoke_rejects_wrong_except_tuple_literal_result(
    tmp_path: Path,
    lines: tuple[int, ...],
    last_issue_changes: dict[str, object],
    message: str,
) -> None:
    body = except_literal_response(lines)
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[-1], dict)
    issues[-1].update(last_issue_changes)
    scenario = Scenario(except_tuple_literal_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常类型元组含常量字面量 {message}" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", EXCEPT_TUPLE_LITERAL_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("lines", "count", "last_issue_changes", "message"),
    [
        pytest.param((), 0, {}, "应恰好包含 3 个问题", id="no-findings"),
        pytest.param((8, 9), 2, {}, "应恰好包含 3 个问题", id="missing-direct"),
        pytest.param((3, 9), 2, {}, "应恰好包含 3 个问题", id="missing-positive"),
        pytest.param((3, 8), 2, {}, "应恰好包含 3 个问题", id="missing-negative"),
        pytest.param((3, 4, 8, 9), 4, {}, "应恰好包含 3 个问题", id="call-argument"),
        pytest.param((3, 8, 9), 2, {}, "数量与列表不一致", id="inconsistent-count"),
        pytest.param((3, 8, 9), 3, {"rule_id": "PY_RAISE_LITERAL"}, "rule_id 不正确", id="rule"),
        pytest.param((3, 8, 9), 3, {"severity": "warning"}, "severity 不正确", id="severity"),
        pytest.param((3, 7, 9), 3, {}, "行号应为 8", id="handler-line"),
        pytest.param((3, 8, 10), 3, {}, "行号应为 9", id="operand-line"),
        pytest.param((8, 3, 9), 3, {}, "行号应为 3", id="wrong-order"),
    ],
)
def test_optimized_smoke_rejects_wrong_except_signed_number_result(
    tmp_path: Path,
    lines: tuple[int, ...],
    count: int,
    last_issue_changes: dict[str, object],
    message: str,
) -> None:
    body = except_literal_response(lines)
    body["issue_count"] = count
    if last_issue_changes:
        issues = body["issues"]
        assert isinstance(issues, list) and isinstance(issues[-1], dict)
        issues[-1].update(last_issue_changes)
    scenario = Scenario(except_signed_number_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常类型中的带符号数字 {message}" in result.stderr
    assert "PASS 异常类型中的带符号数字" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", EXCEPT_SIGNED_NUMBER_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_EXCEPT_LITERAL"}, "rule_id 不正确"),
        ({}, {"severity": "warning"}, "severity 不正确"),
        ({}, {"line": 3}, "行号应为 4"),
    ],
)
@pytest.mark.parametrize("comprehension", [False, True], ids=["literal", "comprehension"])
def test_optimized_smoke_rejects_wrong_except_container_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
    comprehension: bool,
) -> None:
    scenario = Scenario()
    if comprehension:
        body = scenario.except_container_comprehension_body
        label = "异常类型使用容器推导式"
        request = EXCEPT_CONTAINER_COMPREHENSION_REQUEST
    else:
        body = scenario.except_container_literal_body
        label = "异常类型使用容器字面量"
        request = EXCEPT_CONTAINER_LITERAL_REQUEST

    assert isinstance(body, dict)
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"{label} {message}" in result.stderr
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", request)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_EXCEPT_CONTAINER_LITERAL"}, "rule_id 不正确"),
        ({}, {"severity": "warning"}, "severity 不正确"),
        ({}, {"line": 5}, "行号应为 4"),
    ],
    ids=["missing-finding", "wrong-rule-id", "wrong-severity", "wrong-line"],
)
def test_optimized_smoke_rejects_wrong_except_generator_expression_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = except_generator_expression_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(except_generator_expression_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常类型使用生成器表达式 {message}" in result.stderr
    assert "PASS 异常类型使用生成器表达式" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", EXCEPT_GENERATOR_EXPRESSION_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_RAISE_CONTAINER_LITERAL"}, "rule_id 不正确"),
        ({}, {"severity": "warning"}, "severity 不正确"),
        ({}, {"line": 2}, "行号应为 3"),
    ],
    ids=["missing-finding", "wrong-rule-id", "wrong-severity", "raise-line"],
)
def test_optimized_smoke_rejects_wrong_raised_generator_expression_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = raise_generator_expression_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(raise_generator_expression_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"抛出生成器表达式 {message}" in result.stderr
    assert "PASS 抛出生成器表达式" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", RAISE_GENERATOR_EXPRESSION_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_RAISE_LITERAL"}, "rule_id 不正确"),
        ({}, {"severity": "warning"}, "severity 不正确"),
        ({}, {"line": 2}, "行号应为 3"),
    ],
    ids=["missing-finding", "wrong-rule-id", "wrong-severity", "raise-line"],
)
def test_optimized_smoke_rejects_wrong_raised_fstring_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = raise_fstring_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(raise_fstring_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"抛出 f-string {message}" in result.stderr
    assert "PASS 抛出 f-string" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", RAISE_FSTRING_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_RAISE_GENERATOR_EXPRESSION"}, "rule_id 不正确"),
        ({}, {"severity": "warning"}, "severity 不正确"),
        ({}, {"line": 2}, "行号应为 3"),
    ],
    ids=["missing-finding", "wrong-rule-id", "wrong-severity", "raise-line"],
)
def test_optimized_smoke_rejects_wrong_raise_cause_generator_expression_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = raise_cause_generator_expression_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(raise_cause_generator_expression_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常原因为生成器表达式 {message}" in result.stderr
    assert "PASS 异常原因为生成器表达式" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == (
        "POST",
        "/api/v1/reviews",
        RAISE_CAUSE_GENERATOR_EXPRESSION_REQUEST,
    )
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_RAISE_CAUSE_LITERAL"}, "rule_id 不正确"),
        ({}, {"severity": "warning"}, "severity 不正确"),
        ({}, {"line": 2}, "行号应为 3"),
    ],
    ids=["missing-finding", "wrong-rule-id", "wrong-severity", "raise-line"],
)
def test_optimized_smoke_rejects_wrong_raise_cause_fstring_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = raise_cause_fstring_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(raise_cause_fstring_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常原因为 f-string {message}" in result.stderr
    assert "PASS 异常原因为 f-string" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", RAISE_CAUSE_FSTRING_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "issue_changes", "message"),
    [
        ({"issue_count": 0, "issues": []}, {}, "应恰好包含一个问题"),
        ({}, {"rule_id": "PY_EXCEPT_LITERAL"}, "rule_id 不正确"),
        ({}, {"severity": "warning"}, "severity 不正确"),
        ({}, {"line": 3}, "行号应为 4"),
    ],
    ids=["missing-finding", "wrong-rule-id", "wrong-severity", "handler-line"],
)
def test_optimized_smoke_rejects_wrong_except_fstring_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    issue_changes: dict[str, object],
    message: str,
) -> None:
    body = except_fstring_response()
    issues = body["issues"]
    assert isinstance(issues, list) and isinstance(issues[0], dict)
    issues[0].update(issue_changes)
    body.update(response_changes)
    scenario = Scenario(except_fstring_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常类型为 f-string {message}" in result.stderr
    assert "PASS 异常类型为 f-string" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", EXCEPT_FSTRING_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("lines", "count", "last_issue_changes", "message"),
    [
        pytest.param((), 0, {}, "应恰好包含 2 个问题", id="no-findings"),
        pytest.param((5,), 1, {}, "应恰好包含 2 个问题", id="missing-second"),
        pytest.param((5, 6), 1, {}, "数量与列表不一致", id="inconsistent-count"),
        pytest.param(
            (5, 6), 2, {"rule_id": "PY_EXCEPT_LITERAL"}, "rule_id 不正确", id="wrong-rule"
        ),
        pytest.param((5, 6), 2, {"severity": "warning"}, "severity 不正确", id="wrong-severity"),
        pytest.param((5, 7), 2, {}, "行号应为 6", id="wrong-second-line"),
        pytest.param((6, 5), 2, {}, "行号应为 5", id="reversed-lines"),
    ],
)
def test_optimized_smoke_rejects_wrong_except_tuple_fstring_result(
    tmp_path: Path,
    lines: tuple[int, ...],
    count: int,
    last_issue_changes: dict[str, object],
    message: str,
) -> None:
    body = except_fstring_response(lines)
    body["issue_count"] = count
    if last_issue_changes:
        issues = body["issues"]
        assert isinstance(issues, list) and isinstance(issues[-1], dict)
        issues[-1].update(last_issue_changes)
    scenario = Scenario(except_tuple_fstring_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常类型元组含 f-string {message}" in result.stderr
    assert "PASS 异常类型元组含 f-string" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", EXCEPT_TUPLE_FSTRING_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("response_changes", "second_issue_changes", "message"),
    [
        pytest.param(except_container_response(), {}, "应恰好包含 2 个问题", id="no-findings"),
        pytest.param(
            except_container_response((5, "字面量")), {}, "应恰好包含 2 个问题", id="missing-second"
        ),
        pytest.param(
            except_container_response((5, "字面量"), (6, "推导式"), (6, "推导式")),
            {},
            "应恰好包含 2 个问题",
            id="extra-finding",
        ),
        pytest.param({"issue_count": 1}, {}, "数量与列表不一致", id="inconsistent-count"),
        pytest.param({}, {"rule_id": "PY_EXCEPT_LITERAL"}, "rule_id 不正确", id="wrong-rule"),
        pytest.param({}, {"severity": "warning"}, "severity 不正确", id="wrong-severity"),
        pytest.param({}, {"line": 7}, "行号应为 6", id="wrong-second-line"),
        pytest.param(
            except_container_response((6, "推导式"), (5, "字面量")),
            {},
            "行号应为 5",
            id="reversed-lines",
        ),
    ],
)
def test_optimized_smoke_rejects_wrong_except_tuple_container_result(
    tmp_path: Path,
    response_changes: dict[str, object],
    second_issue_changes: dict[str, object],
    message: str,
) -> None:
    scenario = Scenario()
    body = scenario.except_tuple_container_body
    assert isinstance(body, dict)
    if second_issue_changes:
        body["issues"][1].update(second_issue_changes)
    body.update(response_changes)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常类型元组含容器 {message}" in result.stderr
    assert "PASS 异常类型元组含容器" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", EXCEPT_TUPLE_CONTAINER_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1


@pytest.mark.parametrize(
    ("lines", "count", "second_issue_changes", "message"),
    [
        pytest.param((), 0, {}, "应恰好包含 2 个问题", id="no-findings"),
        pytest.param((5,), 1, {}, "应恰好包含 2 个问题", id="missing-second"),
        pytest.param((5, 6, 6), 3, {}, "应恰好包含 2 个问题", id="extra-finding"),
        pytest.param((5, 6), 1, {}, "数量与列表不一致", id="inconsistent-count"),
        pytest.param(
            (5, 6), 2, {"rule_id": "PY_EXCEPT_LITERAL"}, "rule_id 不正确", id="wrong-rule"
        ),
        pytest.param((5, 6), 2, {"severity": "warning"}, "severity 不正确", id="wrong-severity"),
        pytest.param((5, 7), 2, {}, "行号应为 6", id="wrong-second-line"),
        pytest.param((6, 5), 2, {}, "行号应为 5", id="reversed-lines"),
    ],
)
def test_optimized_smoke_rejects_wrong_except_tuple_generator_result(
    tmp_path: Path,
    lines: tuple[int, ...],
    count: int,
    second_issue_changes: dict[str, object],
    message: str,
) -> None:
    body = except_generator_expression_response(lines)
    body["issue_count"] = count
    if second_issue_changes:
        issues = body["issues"]
        assert isinstance(issues, list) and isinstance(issues[1], dict)
        issues[1].update(second_issue_changes)
    scenario = Scenario(except_tuple_generator_body=body)
    with local_server(scenario) as port:
        result = run_smoke(port, tmp_path, optimized=True)

    assert "-O" in result.args
    assert result.returncode == 1
    assert f"异常类型元组含生成器表达式 {message}" in result.stderr
    assert "PASS 异常类型元组含生成器表达式" not in result.stdout
    assert SUCCESS_MESSAGE not in result.stdout
    assert scenario.requests[-1] == ("POST", "/api/v1/reviews", EXCEPT_TUPLE_GENERATOR_REQUEST)
    assert scenario.requests.count(("GET", "/health", None)) == 1
