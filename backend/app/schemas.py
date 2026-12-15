"""定义 API 接收和返回的数据格式。"""

import re
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator

_MAX_GITHUB_REPOSITORY_URL_LENGTH = 2048
_MAX_GITHUB_FILE_PATH_LENGTH = 512


class ReviewRequest(BaseModel):
    """只接收 Python 源码，不把其他类型自动转换成字符串。"""

    code: str = Field(strict=True, min_length=1, max_length=20_000)


class ReviewIssue(BaseModel):
    """一条审查发现，行号从 1 开始。"""

    rule_id: Literal[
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
    ]
    severity: Literal["error", "warning", "info"]
    line: int = Field(ge=1)
    message: str


class ReviewResponse(BaseModel):
    """Python 源码的审查结果。"""

    language: Literal["python"]
    issue_count: int = Field(ge=0)
    issues: list[ReviewIssue]


def parse_github_repository_url(repository_url: str) -> tuple[str, str]:
    """校验 GitHub 仓库主页地址，只返回 owner、repo，不查询网络。"""
    if not 1 <= len(repository_url) <= _MAX_GITHUB_REPOSITORY_URL_LENGTH:
        raise ValueError("仓库地址长度必须为 1–2048 个字符。")

    # urlsplit 会移除部分空白和控制字符，因此必须先检查原始字符串。
    if any(char.isspace() or ord(char) < 32 or 127 <= ord(char) <= 159 for char in repository_url):
        raise ValueError("仓库地址不能包含空白或控制字符。")
    if "%" in repository_url or "\\" in repository_url:
        raise ValueError("仓库地址不能包含百分号编码或反斜杠。")

    try:
        parsed = urlsplit(repository_url)
    except ValueError as error:
        raise ValueError("仓库地址格式无效。") from error

    if parsed.scheme != "https" or parsed.hostname != "github.com":
        raise ValueError("仓库地址必须使用 HTTPS，且域名必须为 github.com。")
    # 精确检查整个域名部分，同时拒绝 userinfo、显式端口及空端口冒号。
    if parsed.netloc.lower() != "github.com":
        raise ValueError("仓库地址不能包含用户信息或端口。")
    # 同时拒绝空的 ? 和 #，它们解析后的 query、fragment 都可能为空。
    if parsed.query or parsed.fragment or "?" in repository_url or "#" in repository_url:
        raise ValueError("仓库地址不能包含查询参数或片段。")

    # 只移除一个末尾斜杠，避免把多个末尾斜杠误当成合法路径。
    parts = parsed.path.removesuffix("/").split("/")
    if len(parts) != 3 or parts[0] != "" or not parts[1] or not parts[2]:
        raise ValueError("仓库路径必须为 /owner/repo，可带一个末尾斜杠。")
    owner, repo = parts[1], parts[2]

    # owner 仅允许 ASCII 字母、数字，以及不连续且不在两端的连字符。
    if re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", owner) is None:
        raise ValueError("owner 只能包含字母、数字和单个内部连字符。")
    if repo in {".", ".."} or re.fullmatch(r"[A-Za-z0-9_.-]+", repo) is None:
        raise ValueError("repo 只能包含字母、数字、点、下划线和连字符，且不能为 . 或 ..。")
    if repo.lower().endswith(".git"):
        raise ValueError("请提供仓库主页地址，而不是以 .git 结尾的克隆地址。")

    # 后续客户端应使用这两个已验证的路径段构造固定 API 地址。
    return owner, repo


class GitHubRepositoryRequest(BaseModel):
    """只接收经过专项校验的 GitHub 仓库 URL，不接收 Token 或 API 地址。"""

    model_config = ConfigDict(extra="forbid")

    repository_url: str = Field(
        strict=True, min_length=1, max_length=_MAX_GITHUB_REPOSITORY_URL_LENGTH
    )

    @field_validator("repository_url")
    @classmethod
    def validate_repository_url(cls, value: str) -> str:
        """类型和长度校验通过后，再检查 URL；保留原始合法字符串。"""
        parse_github_repository_url(value)
        return value


class GitHubRepositoryResponse(BaseModel):
    """仅包含约定的七个字段；上游原始数据的映射由后续客户端负责。"""

    # 仅影响新模型，避免把字符串、布尔值或浮点数悄悄转换成目标类型。
    model_config = ConfigDict(strict=True, extra="forbid")

    full_name: str
    description: str | None
    language: str | None
    stars: int = Field(ge=0)
    default_branch: str
    archived: bool
    html_url: str


def validate_github_file_path(file_path: str) -> str:
    """校验仓库内 Python 文件的相对路径，不访问文件系统，也不规范化输入。"""
    if not isinstance(file_path, str) or not 1 <= len(file_path) <= _MAX_GITHUB_FILE_PATH_LENGTH:
        raise ValueError("文件路径必须是长度为 1–512 的字符串。")

    # 先检查原始字符；白名单同时排除空白、控制字符、编码符号及非 ASCII 字符。
    if re.fullmatch(r"[A-Za-z0-9_./-]+", file_path) is None:
        raise ValueError("文件路径只能包含 ASCII 字母、数字、点、下划线、连字符和 /。")

    # 不清理空段或点段：拒绝绝对路径、重复斜杠和路径穿越，但允许 package..py。
    if any(part in {"", ".", ".."} for part in file_path.split("/")):
        raise ValueError("文件路径必须是相对路径，且不能包含空路径段、. 或 ..。")
    if not file_path.endswith(".py"):
        raise ValueError("文件路径必须以小写 .py 结尾。")

    return file_path


class GitHubFileReviewRequest(BaseModel):
    """仅接收仓库主页地址和仓库内 Python 文件路径。"""

    model_config = ConfigDict(extra="forbid")

    repository_url: str = Field(
        strict=True, min_length=1, max_length=_MAX_GITHUB_REPOSITORY_URL_LENGTH
    )
    file_path: str = Field(strict=True, min_length=1, max_length=_MAX_GITHUB_FILE_PATH_LENGTH)

    @field_validator("repository_url")
    @classmethod
    def validate_repository_url(cls, value: str) -> str:
        """复用已有 URL 规则，保留合法 URL 的原始形式。"""
        parse_github_repository_url(value)
        return value

    @field_validator("file_path")
    @classmethod
    def validate_file_path(cls, value: str) -> str:
        return validate_github_file_path(value)


class GitHubFileReviewResponse(BaseModel):
    """返回文件身份和已有审查结果，不包含完整源码。"""

    model_config = ConfigDict(strict=True, extra="forbid")

    repository_url: str
    file_path: str
    review: ReviewResponse


# 这是本项目的输入限制，不代表 GitHub 官方的 PR 编号上限。
_MAX_GITHUB_PULL_NUMBER = 2_147_483_647


def validate_github_pull_number(pull_number: object) -> int:
    """只接受范围内的真正整数，不转换字符串、浮点数或布尔值。"""
    # bool 是 int 的子类，因此这里不能使用 isinstance(value, int)。
    if type(pull_number) is not int or not 1 <= pull_number <= _MAX_GITHUB_PULL_NUMBER:
        raise ValueError("PR 编号必须是 1–2147483647 范围内的整数。")
    return pull_number


class GitHubPullRequestRequest(BaseModel):
    """PR 概览的查询条件，只接收仓库主页地址和 PR 编号。"""

    model_config = ConfigDict(strict=True, extra="forbid")

    repository_url: str = Field(min_length=1, max_length=_MAX_GITHUB_REPOSITORY_URL_LENGTH)
    pull_number: int = Field(ge=1, le=_MAX_GITHUB_PULL_NUMBER)

    @field_validator("repository_url")
    @classmethod
    def validate_repository_url(cls, value: str) -> str:
        parse_github_repository_url(value)
        return value

    @field_validator("pull_number", mode="before")
    @classmethod
    def validate_pull_number(cls, value: object) -> int:
        """在 Pydantic 转换类型之前复用纯函数，保留严格的编号规则。"""
        return validate_github_pull_number(value)


class GitHubPullRequestResponse(BaseModel):
    """只返回约定的十四个平铺字段，上游对象的映射留给客户端。"""

    model_config = ConfigDict(strict=True, extra="forbid")

    repository_url: str = Field(min_length=1, max_length=_MAX_GITHUB_REPOSITORY_URL_LENGTH)
    pull_number: int = Field(ge=1, le=_MAX_GITHUB_PULL_NUMBER)
    title: str = Field(min_length=1)
    state: Literal["open", "closed"]
    draft: bool
    merged: bool
    html_url: str = Field(min_length=1)
    base_ref: str = Field(min_length=1)
    head_ref: str = Field(min_length=1)
    base_sha: str = Field(min_length=40, max_length=40)
    head_sha: str = Field(min_length=40, max_length=40)
    changed_files: int = Field(ge=0)
    additions: int = Field(ge=0)
    deletions: int = Field(ge=0)

    @field_validator("repository_url")
    @classmethod
    def validate_repository_url(cls, value: str) -> str:
        parse_github_repository_url(value)
        return value

    @field_validator("pull_number", mode="before")
    @classmethod
    def validate_pull_number(cls, value: object) -> int:
        return validate_github_pull_number(value)

    @field_validator("base_sha", "head_sha")
    @classmethod
    def validate_commit_sha(cls, value: str) -> str:
        # fullmatch 要求整个字符串匹配，不能接受尾部换行或隐式改写大小写。
        if re.fullmatch(r"[0-9a-f]{40}", value) is None:
            raise ValueError("提交 SHA 必须是 40 位小写十六进制字符串。")
        return value


# 单页固定 30 项；页码上限是本项目的策略，不代表完整文件列表。
_MAX_GITHUB_PULL_REQUEST_FILES_PAGE = 100
_GITHUB_PULL_REQUEST_FILES_PER_PAGE = 30


def validate_github_pull_request_files_page(page: object) -> int:
    """页码必须是真正的整数，不自动转换其他类型。"""
    if type(page) is not int or not 1 <= page <= _MAX_GITHUB_PULL_REQUEST_FILES_PAGE:
        raise ValueError("PR 文件列表页码必须是 1–100 范围内的整数。")
    return page


class GitHubPullRequestFilesRequest(BaseModel):
    """只查询 PR 文件列表的一页，不自动翻页或接收自定义每页数量。"""

    model_config = ConfigDict(strict=True, extra="forbid")

    repository_url: str = Field(min_length=1, max_length=_MAX_GITHUB_REPOSITORY_URL_LENGTH)
    pull_number: int = Field(ge=1, le=_MAX_GITHUB_PULL_NUMBER)
    page: int = Field(default=1, ge=1, le=_MAX_GITHUB_PULL_REQUEST_FILES_PAGE)

    @field_validator("repository_url")
    @classmethod
    def validate_repository_url(cls, value: str) -> str:
        parse_github_repository_url(value)
        return value

    @field_validator("pull_number", mode="before")
    @classmethod
    def validate_pull_number(cls, value: object) -> int:
        return validate_github_pull_number(value)

    @field_validator("page", mode="before")
    @classmethod
    def validate_page(cls, value: object) -> int:
        return validate_github_pull_request_files_page(value)


class GitHubPullRequestFile(BaseModel):
    """文件名仅作元数据展示，不把它当成本地路径或文件下载参数。"""

    model_config = ConfigDict(strict=True, extra="forbid")

    filename: str = Field(min_length=1)
    status: Literal["added", "removed", "modified", "renamed", "copied", "changed", "unchanged"]
    additions: int = Field(ge=0)
    deletions: int = Field(ge=0)
    changes: int = Field(ge=0)
    previous_filename: str | None = Field(default=None, min_length=1)


class GitHubPullRequestFilesResponse(BaseModel):
    """返回单页文件元数据，不推断完整性、下一页或源码内容。"""

    model_config = ConfigDict(strict=True, extra="forbid")

    repository_url: str = Field(min_length=1, max_length=_MAX_GITHUB_REPOSITORY_URL_LENGTH)
    pull_number: int = Field(ge=1, le=_MAX_GITHUB_PULL_NUMBER)
    page: int = Field(ge=1, le=_MAX_GITHUB_PULL_REQUEST_FILES_PAGE)
    # 使用严格 int 边界，避免 Literal[30] 按相等性接受 30.0。
    per_page: int = Field(
        ge=_GITHUB_PULL_REQUEST_FILES_PER_PAGE, le=_GITHUB_PULL_REQUEST_FILES_PER_PAGE
    )
    files: list[GitHubPullRequestFile] = Field(max_length=_GITHUB_PULL_REQUEST_FILES_PER_PAGE)

    @field_validator("repository_url")
    @classmethod
    def validate_repository_url(cls, value: str) -> str:
        parse_github_repository_url(value)
        return value

    @field_validator("pull_number", mode="before")
    @classmethod
    def validate_pull_number(cls, value: object) -> int:
        return validate_github_pull_number(value)

    @field_validator("page", mode="before")
    @classmethod
    def validate_page(cls, value: object) -> int:
        return validate_github_pull_request_files_page(value)


class GitHubPullRequestFileReviewRequest(BaseModel):
    """指定 PR 中一个 Python 文件；来源仓库和提交由后续客户端确定。"""

    model_config = ConfigDict(strict=True, extra="forbid")

    repository_url: str = Field(min_length=1, max_length=_MAX_GITHUB_REPOSITORY_URL_LENGTH)
    pull_number: int = Field(ge=1, le=_MAX_GITHUB_PULL_NUMBER)
    file_path: str = Field(min_length=1, max_length=_MAX_GITHUB_FILE_PATH_LENGTH)

    @field_validator("repository_url")
    @classmethod
    def validate_repository_url(cls, value: str) -> str:
        parse_github_repository_url(value)
        return value

    @field_validator("pull_number", mode="before")
    @classmethod
    def validate_pull_number(cls, value: object) -> int:
        return validate_github_pull_number(value)

    @field_validator("file_path")
    @classmethod
    def validate_file_path(cls, value: str) -> str:
        return validate_github_file_path(value)


class GitHubPullRequestFileReviewResponse(BaseModel):
    """记录实际来源和提交，复用整文件审查结果，不包含源码或 diff。"""

    model_config = ConfigDict(strict=True, extra="forbid")

    repository_url: str = Field(min_length=1, max_length=_MAX_GITHUB_REPOSITORY_URL_LENGTH)
    pull_number: int = Field(ge=1, le=_MAX_GITHUB_PULL_NUMBER)
    file_path: str = Field(min_length=1, max_length=_MAX_GITHUB_FILE_PATH_LENGTH)
    head_repository_url: str = Field(min_length=1, max_length=_MAX_GITHUB_REPOSITORY_URL_LENGTH)
    head_sha: str = Field(min_length=40, max_length=40)
    review: ReviewResponse

    @field_validator("repository_url", "head_repository_url")
    @classmethod
    def validate_repository_url(cls, value: str) -> str:
        parse_github_repository_url(value)
        return value

    @field_validator("pull_number", mode="before")
    @classmethod
    def validate_pull_number(cls, value: object) -> int:
        return validate_github_pull_number(value)

    @field_validator("file_path")
    @classmethod
    def validate_file_path(cls, value: str) -> str:
        return validate_github_file_path(value)

    @field_validator("head_sha")
    @classmethod
    def validate_commit_sha(cls, value: str) -> str:
        # fullmatch 拒绝尾部换行；版本标识不自动去空格或转换大小写。
        if re.fullmatch(r"[0-9a-f]{40}", value) is None:
            raise ValueError("提交 SHA 必须是 40 位小写十六进制字符串。")
        return value


# 这是本项目的批量审查配额；调用方必须明确提供路径，不自动筛选 PR 文件。
_MAX_GITHUB_PULL_REQUEST_REVIEW_FILES = 3


def validate_github_pull_request_file_paths(file_paths: object) -> list[str]:
    """只接受 1–3 个不同的 Python 路径；返回新列表，保留顺序和原始大小写。"""
    if type(file_paths) is not list:
        raise ValueError("PR 文件路径必须是列表。")
    if not 1 <= len(file_paths) <= _MAX_GITHUB_PULL_REQUEST_REVIEW_FILES:
        raise ValueError("PR 文件路径列表必须包含 1–3 项。")
    paths = [validate_github_file_path(path) for path in file_paths]
    # Git 路径区分大小写，不做排序、去重或路径规范化来掩盖无效输入。
    if len(set(paths)) != len(paths):
        raise ValueError("PR 文件路径不能重复。")
    return paths


class GitHubPullRequestBatchFileReviewRequest(BaseModel):
    """指定同一个 PR 的少量文件；来源仓库与固定 SHA 由后续客户端确定。"""

    model_config = ConfigDict(strict=True, extra="forbid")

    repository_url: str = Field(min_length=1, max_length=_MAX_GITHUB_REPOSITORY_URL_LENGTH)
    pull_number: int = Field(ge=1, le=_MAX_GITHUB_PULL_NUMBER)
    file_paths: list[str] = Field(min_length=1, max_length=_MAX_GITHUB_PULL_REQUEST_REVIEW_FILES)

    @field_validator("repository_url")
    @classmethod
    def validate_repository_url(cls, value: str) -> str:
        parse_github_repository_url(value)
        return value

    @field_validator("pull_number", mode="before")
    @classmethod
    def validate_pull_number(cls, value: object) -> int:
        return validate_github_pull_number(value)

    @field_validator("file_paths", mode="before")
    @classmethod
    def validate_file_paths(cls, value: object) -> list[str]:
        return validate_github_pull_request_file_paths(value)


class GitHubPullRequestBatchFileReviewItem(BaseModel):
    """一个文件的完整审查结果，不携带源码、独立来源或部分失败信息。"""

    model_config = ConfigDict(strict=True, extra="forbid")

    file_path: str = Field(min_length=1, max_length=_MAX_GITHUB_FILE_PATH_LENGTH)
    review: ReviewResponse

    @field_validator("file_path")
    @classmethod
    def validate_file_path(cls, value: str) -> str:
        return validate_github_file_path(value)


class GitHubPullRequestBatchFileReviewResponse(BaseModel):
    """整批共用一个来源仓库和头提交；files 按调用方的路径顺序组装。"""

    model_config = ConfigDict(strict=True, extra="forbid")

    repository_url: str = Field(min_length=1, max_length=_MAX_GITHUB_REPOSITORY_URL_LENGTH)
    pull_number: int = Field(ge=1, le=_MAX_GITHUB_PULL_NUMBER)
    head_repository_url: str = Field(min_length=1, max_length=_MAX_GITHUB_REPOSITORY_URL_LENGTH)
    head_sha: str = Field(min_length=40, max_length=40)
    files: list[GitHubPullRequestBatchFileReviewItem] = Field(
        min_length=1, max_length=_MAX_GITHUB_PULL_REQUEST_REVIEW_FILES
    )

    @field_validator("repository_url", "head_repository_url")
    @classmethod
    def validate_repository_url(cls, value: str) -> str:
        parse_github_repository_url(value)
        return value

    @field_validator("pull_number", mode="before")
    @classmethod
    def validate_pull_number(cls, value: object) -> int:
        return validate_github_pull_number(value)

    @field_validator("head_sha")
    @classmethod
    def validate_commit_sha(cls, value: str) -> str:
        if re.fullmatch(r"[0-9a-f]{40}", value) is None:
            raise ValueError("提交 SHA 必须是 40 位小写十六进制字符串。")
        return value

    @field_validator("files")
    @classmethod
    def validate_files(
        cls, value: list[GitHubPullRequestBatchFileReviewItem]
    ) -> list[GitHubPullRequestBatchFileReviewItem]:
        validate_github_pull_request_file_paths([item.file_path for item in value])
        return value
