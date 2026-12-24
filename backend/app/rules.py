"""独立的 AST 节点规则及统一收集器，不执行提交的源码。"""

import ast

from .schemas import ReviewIssue


def check_eval(node: ast.AST) -> ReviewIssue | None:
    """识别直接调用的 eval(...)；不匹配时返回 None。"""
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "eval":
        return ReviewIssue(
            rule_id="PY_EVAL",
            severity="error",
            line=node.lineno,
            message="避免使用 eval()；它可能执行不可信的代码。",
        )
    return None


def check_print(node: ast.AST) -> ReviewIssue | None:
    """识别直接调用的 print(...)；不推断对象方法或函数别名。"""
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
        return ReviewIssue(
            rule_id="PY_PRINT",
            severity="info",
            line=node.lineno,
            message="发现 print() 调用；请确认是否需要保留调试输出。",
        )
    return None


def check_bare_except(node: ast.AST) -> ReviewIssue | None:
    """识别没有指定异常类型的 except:。"""
    if isinstance(node, ast.ExceptHandler) and node.type is None:
        return ReviewIssue(
            rule_id="PY_BARE_EXCEPT",
            severity="warning",
            line=node.lineno,
            message="避免使用裸 except:；请指定需要捕获的异常类型。",
        )
    return None


def check_broad_except_pass(node: ast.AST) -> ReviewIssue | None:
    """识别直接或通过元组广泛捕获异常后只执行 pass 的处理分支。"""
    if (
        not isinstance(node, ast.ExceptHandler)
        or node.type is None
        or len(node.body) != 1
        or not isinstance(node.body[0], ast.Pass)
    ):
        return None

    # 只看最外层的直接名称。同一分支即使包含多个宽泛类型，也只提醒一次。
    types = node.type.elts if isinstance(node.type, ast.Tuple) else (node.type,)
    if not any(
        isinstance(item, ast.Name) and item.id in ("Exception", "BaseException") for item in types
    ):
        return None

    return ReviewIssue(
        rule_id="PY_BROAD_EXCEPT_PASS",
        severity="warning",
        line=node.lineno,
        message="广泛捕获异常后直接忽略，可能掩盖错误；请确认是否需要处理或重新抛出异常。",
    )


def _except_boolean_issue(handler: ast.ExceptHandler, expression: ast.BoolOp) -> ReviewIssue:
    """直接写法保留原来的处理器行号，元组中的每个表达式单独定位。"""
    if isinstance(handler.type, ast.Tuple):
        line = expression.lineno
        message = (
            "异常类型元组中的布尔表达式只会返回其中一个值。若要捕获多个异常类型，请用逗号分隔。"
        )
    else:
        line = handler.lineno
        message = "异常类型中的布尔表达式会先求值。若要捕获多个异常类型，请使用元组。"
    return ReviewIssue(
        rule_id="PY_EXCEPT_BOOLEAN_OPERATOR",
        severity="warning",
        line=line,
        message=message,
    )


def _is_signed_number_literal(node: ast.AST) -> bool:
    """只匹配单层正负号作用于数字常量的写法，用精确类型排除布尔值。"""
    return (
        isinstance(node, ast.UnaryOp)
        and isinstance(node.op, (ast.UAdd, ast.USub))
        and isinstance(node.operand, ast.Constant)
        and type(node.operand.value) in (int, float, complex)
    )


def check_except_type_elements(node: ast.AST) -> list[ReviewIssue]:
    """检查异常类型本身或异常类型元组的最外层元素。"""
    if not isinstance(node, ast.ExceptHandler) or node.type is None:
        return []

    # 按元素顺序一起检查各类表达式，同一行的结果也保留书写顺序。
    exception_type = node.type
    elements = exception_type.elts if isinstance(exception_type, ast.Tuple) else (exception_type,)
    issues: list[ReviewIssue] = []
    for element in elements:
        if isinstance(element, ast.BoolOp):
            issues.append(_except_boolean_issue(node, element))
        elif isinstance(element, ast.Constant) or _is_signed_number_literal(element):
            issues.append(
                ReviewIssue(
                    rule_id="PY_EXCEPT_LITERAL",
                    severity="error",
                    line=element.lineno,
                    message="except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。",
                )
            )
        elif isinstance(element, ast.JoinedStr):
            issues.append(
                ReviewIssue(
                    rule_id="PY_EXCEPT_FSTRING",
                    severity="error",
                    line=element.lineno,
                    message="except 或 except* 不能使用 f-string 作为异常类型，请使用异常类或异常类元组。",
                )
            )
        elif isinstance(element, (ast.List, ast.Dict, ast.Set)):
            issues.append(_except_container_issue(element, "字面量"))
        elif isinstance(element, (ast.ListComp, ast.DictComp, ast.SetComp)):
            issues.append(_except_container_issue(element, "推导式"))
        elif isinstance(element, ast.GeneratorExp):
            issues.append(
                ReviewIssue(
                    rule_id="PY_EXCEPT_GENERATOR_EXPRESSION",
                    severity="error",
                    line=element.lineno,
                    message="except 或 except* 不能使用生成器表达式作为异常类型。捕获多个异常类时请使用元组。",
                )
            )
    return issues


def _except_container_issue(element: ast.expr, expression_kind: str) -> ReviewIssue:
    return ReviewIssue(
        rule_id="PY_EXCEPT_CONTAINER_LITERAL",
        severity="error",
        line=element.lineno,
        message=f"except 或 except* 不能使用列表、字典或集合{expression_kind}作为异常类型。捕获多个异常类时请使用元组。",
    )


def check_assert_tuple(node: ast.AST) -> ReviewIssue | None:
    """报告条件直接为可确定非空元组的 assert。"""
    if not isinstance(node, ast.Assert) or not isinstance(node.test, ast.Tuple):
        return None
    # 星号展开可能不产生元素，因此至少要有一个普通元素。
    if all(isinstance(element, ast.Starred) for element in node.test.elts):
        return None
    return ReviewIssue(
        rule_id="PY_ASSERT_TUPLE",
        severity="warning",
        line=node.lineno,
        message="非空元组作为断言条件时总为真。若要附加错误消息，请写成 assert 条件, 消息。",
    )


def check_raise_literal(node: ast.AST) -> ReviewIssue | None:
    """识别直接抛出的常量或带符号数字，统一定位到 raise 所在行。"""
    if not isinstance(node, ast.Raise) or node.exc is None:
        return None
    if isinstance(node.exc, ast.Constant) or _is_signed_number_literal(node.exc):
        return ReviewIssue(
            rule_id="PY_RAISE_LITERAL",
            severity="error",
            line=node.lineno,
            message='raise 不能抛出常量字面量，请使用异常类或异常实例，例如 ValueError("错误说明")。',
        )
    return None


def check_raise_fstring(node: ast.AST) -> ReviewIssue | None:
    """识别 raise 直接抛出的 f-string。"""
    if isinstance(node, ast.Raise) and isinstance(node.exc, ast.JoinedStr):
        return ReviewIssue(
            rule_id="PY_RAISE_FSTRING",
            severity="error",
            line=node.exc.lineno,
            message="raise 不能直接抛出 f-string，请将字符串作为异常实例的消息。",
        )
    return None


def check_raise_container_literal(node: ast.AST) -> ReviewIssue | None:
    """识别 raise 直接抛出的容器字面量或推导式。"""
    if not isinstance(node, ast.Raise):
        return None

    raised = node.exc
    if isinstance(raised, (ast.List, ast.Tuple, ast.Dict, ast.Set)):
        message = "raise 不能直接抛出列表、元组、字典或集合字面量，请使用异常类或异常实例。"
    elif isinstance(raised, (ast.ListComp, ast.DictComp, ast.SetComp)):
        message = "raise 不能直接抛出列表、字典或集合推导式，请使用异常类或异常实例。"
    else:
        return None

    return ReviewIssue(
        rule_id="PY_RAISE_CONTAINER_LITERAL",
        severity="error",
        line=raised.lineno,
        message=message,
    )


def check_raise_generator_expression(node: ast.AST) -> ReviewIssue | None:
    """识别 raise 直接抛出的生成器表达式。"""
    if isinstance(node, ast.Raise) and isinstance(node.exc, ast.GeneratorExp):
        return ReviewIssue(
            rule_id="PY_RAISE_GENERATOR_EXPRESSION",
            severity="error",
            line=node.exc.lineno,
            message="raise 不能直接抛出生成器表达式，请使用异常类或异常实例。",
        )
    return None


def check_raise_cause_literal(node: ast.AST) -> ReviewIssue | None:
    """识别 from 后除 None 外的直接常量或带符号数字，定位到原因的起始行。"""
    if not isinstance(node, ast.Raise) or node.cause is None:
        return None

    cause = node.cause
    invalid_constant = isinstance(cause, ast.Constant) and cause.value is not None
    if invalid_constant or _is_signed_number_literal(cause):
        return ReviewIssue(
            rule_id="PY_RAISE_CAUSE_LITERAL",
            severity="error",
            line=cause.lineno,
            message="raise from 的异常原因必须是异常类、异常实例或 None，不能使用其他常量字面量。",
        )
    return None


def check_raise_cause_fstring(node: ast.AST) -> ReviewIssue | None:
    """识别直接作为 raise from 异常原因的 f-string。"""
    if isinstance(node, ast.Raise) and isinstance(node.cause, ast.JoinedStr):
        return ReviewIssue(
            rule_id="PY_RAISE_CAUSE_FSTRING",
            severity="error",
            line=node.cause.lineno,
            message="raise from 的异常原因不能使用 f-string，请使用异常类、异常实例或 None。",
        )
    return None


def check_raise_cause_container_literal(node: ast.AST) -> ReviewIssue | None:
    """识别 raise from 后直接使用的容器字面量或推导式。"""
    if not isinstance(node, ast.Raise):
        return None

    cause = node.cause
    if isinstance(cause, (ast.List, ast.Tuple, ast.Dict, ast.Set)):
        message = "raise from 的异常原因不能使用列表、元组、字典或集合字面量，请使用异常类、异常实例或 None。"
    elif isinstance(cause, (ast.ListComp, ast.DictComp, ast.SetComp)):
        message = (
            "raise from 的异常原因不能使用列表、字典或集合推导式，请使用异常类、异常实例或 None。"
        )
    else:
        return None

    return ReviewIssue(
        rule_id="PY_RAISE_CAUSE_CONTAINER_LITERAL",
        severity="error",
        line=cause.lineno,
        message=message,
    )


def check_raise_cause_generator_expression(node: ast.AST) -> ReviewIssue | None:
    """识别 raise from 后直接使用的生成器表达式。"""
    if isinstance(node, ast.Raise) and isinstance(node.cause, ast.GeneratorExp):
        return ReviewIssue(
            rule_id="PY_RAISE_CAUSE_GENERATOR_EXPRESSION",
            severity="error",
            line=node.cause.lineno,
            message="raise from 的异常原因不能使用生成器表达式，请使用异常类、异常实例或 None。",
        )
    return None


def _is_identity_literal(node: ast.AST) -> bool:
    """识别直接字面量或单层带符号数字，不计算表达式的值。"""
    if isinstance(node, ast.Constant):
        # 精确类型排除 bool；None 和省略号也不作为触发端。
        return type(node.value) in (str, bytes, int, float, complex)
    return _is_signed_number_literal(node)


def check_literal_identity(node: ast.AST) -> ReviewIssue | None:
    """逐对检查当前比较，含目标字面量的身份比较最多报告一次。"""
    if not isinstance(node, ast.Compare):
        return None

    left = node.left
    for operator, right in zip(node.ops, node.comparators, strict=True):
        if isinstance(operator, (ast.Is, ast.IsNot)) and (
            _is_identity_literal(left) or _is_identity_literal(right)
        ):
            return ReviewIssue(
                rule_id="PY_LITERAL_IDENTITY",
                severity="warning",
                line=node.lineno,
                message="使用 is / is not 比较字面量可能产生非预期结果；请确认是否应使用 == / !=。",
            )
        # 所有运算符都推进相邻操作数，避免把 == 那一对的字面量误配给 is。
        left = right
    return None


def check_mutable_defaults(node: ast.AST) -> list[ReviewIssue]:
    """检查直接作为默认值的可变容器字面量和推导式。"""
    issues: list[ReviewIssue] = []
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
        return issues

    # 只检查默认表达式本身；必填关键字参数对应 None，不递归推断变量或调用。
    for default in (*node.args.defaults, *node.args.kw_defaults):
        if isinstance(
            default, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)
        ):
            issues.append(
                ReviewIssue(
                    rule_id="PY_MUTABLE_DEFAULT",
                    severity="warning",
                    line=default.lineno,
                    message="可变默认参数可能在多次调用间共享状态；建议使用 None，并在函数内创建新对象。",
                )
            )
    return issues


def check_duplicate_dict_string_keys(node: ast.AST) -> list[ReviewIssue]:
    """检查当前字典中重复写出的字符串键，定位到每次重复出现的位置。"""
    if not isinstance(node, ast.Dict):
        return []

    seen: set[str] = set()
    issues: list[ReviewIssue] = []
    for key in node.keys:
        # 字典展开（**other）的键在 AST 中是 None，和其他非字面量键一起跳过。
        if not isinstance(key, ast.Constant) or not isinstance(key.value, str):
            continue
        if key.value in seen:
            issues.append(
                ReviewIssue(
                    rule_id="PY_DUPLICATE_DICT_STRING_KEY",
                    severity="warning",
                    line=key.lineno,
                    message="同一字典中的字符串键重复，后面的值会覆盖前面的值。",
                )
            )
        seen.add(key.value)
    return issues


def check_finally_returns(node: ast.AST) -> list[ReviewIssue]:
    """报告当前 finally 块中直接出现的每条 return。"""
    if not isinstance(node, (ast.Try, ast.TryStar)):
        return []

    return [
        ReviewIssue(
            rule_id="PY_FINALLY_RETURN",
            severity="warning",
            line=statement.lineno,
            message="finally 中的 return 可能覆盖原返回值或抑制异常。",
        )
        for statement in node.finalbody
        if isinstance(statement, ast.Return)
    ]


def check_finally_loop_control(node: ast.AST) -> list[ReviewIssue]:
    """报告当前 finally 块中直接出现的每条 break 或 continue。"""
    if not isinstance(node, (ast.Try, ast.TryStar)):
        return []

    # 只看直接语句，避免把 finally 内部循环的正常跳转也报告为问题。
    return [
        ReviewIssue(
            rule_id="PY_FINALLY_LOOP_CONTROL",
            severity="warning",
            line=statement.lineno,
            message="finally 中的 break 或 continue 可能让异常无法继续向外传播。",
        )
        for statement in node.finalbody
        if isinstance(statement, (ast.Break, ast.Continue))
    ]


def collect_issues(tree: ast.AST) -> list[ReviewIssue]:
    """只遍历一次 AST，对每个节点依次调用规则，收集匹配的问题。"""
    checks = (
        check_eval,
        check_print,
        check_bare_except,
        check_broad_except_pass,
        check_assert_tuple,
        check_raise_literal,
        check_raise_fstring,
        check_raise_container_literal,
        check_raise_generator_expression,
        check_raise_cause_literal,
        check_raise_cause_fstring,
        check_raise_cause_container_literal,
        check_raise_cause_generator_expression,
        check_literal_identity,
    )
    issues: list[ReviewIssue] = []

    # 遍历顺序沿用 ast.walk；每条规则只检查当前节点，不再遍历整棵树。
    for node in ast.walk(tree):
        for check in checks:
            issue = check(node)
            if issue is not None:
                issues.append(issue)
        issues.extend(check_except_type_elements(node))
        issues.extend(check_mutable_defaults(node))
        issues.extend(check_duplicate_dict_string_keys(node))
        issues.extend(check_finally_returns(node))
        issues.extend(check_finally_loop_control(node))

    return issues
