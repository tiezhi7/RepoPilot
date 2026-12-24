"""批量路由、真实客户端与审查器的离线集成；只模拟 GitHub 传输。"""

import base64
import json
import socket
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import NoReturn

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

import app.main as main_module
from app.github_client import (
    GitHubClientError,
    GitHubFileTooLargeError,
    GitHubForbiddenError,
    GitHubNetworkError,
    GitHubNotFoundError,
    GitHubPullRequestPythonFileContent,
    GitHubPullRequestPythonFiles,
    GitHubPullRequestSourceUnavailableError,
    GitHubRateLimitError,
    GitHubRedirectError,
    GitHubRepositoryClient,
    GitHubTimeoutError,
    GitHubUnsupportedFileError,
    GitHubUpstreamError,
)
from app.main import app
from app.reviewer import review_python
from app.schemas import ReviewIssue

API_PATH = "/api/v1/github/pull-request/batch-file-review"
REPOSITORY_URL = "https://GITHUB.COM/Sample-Owner/Sample-Repo/"
FILE_PATHS = ["src/z.py", "src/a.py", "Src/B.py"]
HEAD_SHA = "a1" * 20
ERROR_CASES = [
    (GitHubNotFoundError, 404, "仓库、PR、提交或文件不存在或不可公开访问。"),
    (GitHubRateLimitError, 503, "GitHub 请求受到限流，请稍后重试。"),
    (GitHubForbiddenError, 502, "GitHub 拒绝访问该仓库、PR 或文件。"),
    (GitHubRedirectError, 502, "GitHub 返回了重定向，请使用仓库当前的主页地址。"),
    (GitHubUpstreamError, 502, "GitHub 返回了无效或非预期的 PR 文件读取响应。"),
    (GitHubTimeoutError, 504, "GitHub 请求超时。"),
    (GitHubNetworkError, 502, "GitHub 网络请求失败。"),
    (GitHubFileTooLargeError, 422, "Python 文件超过大小限制，最多允许 20000 字节。"),
    (GitHubUnsupportedFileError, 422, "GitHub 文件类型或编码不受支持。"),
    (GitHubPullRequestSourceUnavailableError, 422, "PR 来源仓库不可用于公开文件审查。"),
]


@pytest.fixture(autouse=True)
def forbid_external_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_network(*_args: object, **_kwargs: object) -> NoReturn:
        pytest.fail("批量 API 测试禁止真实上游 HTTP 请求和 DNS 查询")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", fail_network)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", fail_network)
    for name in ("getaddrinfo", "gethostbyname", "gethostbyname_ex"):
        monkeypatch.setattr(socket, name, fail_network)


@pytest.fixture(autouse=True)
def restore_dependency_overrides() -> Iterator[None]:
    previous = app.dependency_overrides.copy()
    app.dependency_overrides.clear()
    try:
        yield
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


class TrackingStream(httpx.SyncByteStream):
    def __init__(
        self, steps: list[bytes | Exception], close_error: httpx.RequestError | None = None
    ) -> None:
        self.steps = steps
        self.close_error = close_error
        self.close_count = 0

    def __iter__(self) -> Iterator[bytes]:
        for step in self.steps:
            if isinstance(step, Exception):
                raise step
            yield step

    def close(self) -> None:
        self.close_count += 1
        if self.close_error is not None:
            raise self.close_error


class TrackingTransport(httpx.MockTransport):
    def __init__(self, handler: Callable[[httpx.Request], httpx.Response]) -> None:
        super().__init__(handler)
        self.close_count = 0

    def close(self) -> None:
        self.close_count += 1
        super().close()


@dataclass
class MockUpstream:
    sources: dict[str, str] = field(default_factory=lambda: {path: "pass\n" for path in FILE_PATHS})
    source_name: str = "contributor/sample-fork"
    payload_overrides: dict[str, object] = field(default_factory=dict)
    status_overrides: dict[str, int] = field(default_factory=dict)
    stream_steps: dict[str, list[bytes | Exception]] = field(default_factory=dict)
    close_errors: dict[str, httpx.RequestError] = field(default_factory=dict)
    fetch_error: Exception | None = None
    fetch_result: GitHubPullRequestPythonFiles | None = None
    fetch_calls: list[tuple[str, int, list[str]]] = field(default_factory=list)
    requests: list[httpx.Request] = field(default_factory=list)
    responses: list[httpx.Response] = field(default_factory=list)
    streams: list[TrackingStream] = field(default_factory=list)
    clients: list[GitHubRepositoryClient] = field(default_factory=list)
    transports: list[TrackingTransport] = field(default_factory=list)

    def payload(self, phase: str) -> object:
        if phase in self.payload_overrides:
            return self.payload_overrides[phase]
        if phase == "pr":
            return {
                "number": 42,
                "title": "批量审查示例",
                "state": "open",
                "draft": False,
                "merged": False,
                "html_url": "https://github.com/Sample-Owner/Sample-Repo/pull/42",
                "base": {"ref": "main", "sha": "b2" * 20},
                "head": {
                    "ref": "feature/中文",
                    "sha": HEAD_SHA,
                    "repo": {"full_name": self.source_name, "private": False},
                },
                "changed_files": 0,
                "additions": 0,
                "deletions": 0,
                "diff_url": "http://127.0.0.1/RAW_SECRET",
            }
        source = self.sources[phase].encode("utf-8")
        return {
            "type": "file",
            "encoding": "base64",
            "size": len(source),
            "path": phase,
            "name": phase.rsplit("/", 1)[-1],
            "content": base64.b64encode(source).decode("ascii"),
            "download_url": "http://127.0.0.1/RAW_SECRET",
        }

    def respond(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert all(response.is_closed for response in self.responses)
        if request.url.path == "/repos/Sample-Owner/Sample-Repo/pulls/42":
            phase = "pr"
            assert not request.url.params
        else:
            prefix = f"/repos/{self.source_name}/contents/"
            if not request.url.path.startswith(prefix):
                pytest.fail(f"非预期上游请求：{request.url}")
            phase = request.url.path.removeprefix(prefix)
            assert phase in self.sources
            assert dict(request.url.params) == {"ref": HEAD_SHA}
        body = json.dumps(self.payload(phase), ensure_ascii=True).encode("utf-8")
        stream = TrackingStream(self.stream_steps.get(phase, [body]), self.close_errors.get(phase))
        response = httpx.Response(self.status_overrides.get(phase, 200), stream=stream)
        self.streams.append(stream)
        self.responses.append(response)
        return response

    def new_client(self) -> GitHubRepositoryClient:
        transport = TrackingTransport(self.respond)
        client = GitHubRepositoryClient(transport=transport)
        self.transports.append(transport)
        self.clients.append(client)
        return client


def assert_resources_closed(upstream: MockUpstream, *, clients: int, responses: int) -> None:
    assert len(upstream.clients) == len(upstream.transports) == clients
    assert len(upstream.responses) == len(upstream.streams) == responses
    assert all(client.is_closed for client in upstream.clients)
    assert all(transport.close_count == 1 for transport in upstream.transports)
    assert all(response.is_closed for response in upstream.responses)
    assert all(stream.close_count == 1 for stream in upstream.streams)


@pytest.fixture
def upstream(monkeypatch: pytest.MonkeyPatch) -> MockUpstream:
    value = MockUpstream()
    # 保留生产依赖的 with/yield，仅在构造客户端时注入离线传输。
    monkeypatch.setattr(main_module, "GitHubRepositoryClient", value.new_client)
    original_fetch = GitHubRepositoryClient.fetch_pull_request_python_files

    def fetch(
        client: GitHubRepositoryClient, repository_url: str, pull_number: int, file_paths: list[str]
    ) -> GitHubPullRequestPythonFiles:
        value.fetch_calls.append((repository_url, pull_number, file_paths.copy()))
        if value.fetch_error is not None:
            raise value.fetch_error
        if value.fetch_result is not None:
            return value.fetch_result
        return original_fetch(client, repository_url, pull_number, file_paths)

    def forbidden(*_args: object, **_kwargs: object) -> NoReturn:
        pytest.fail("批量路由不得调用单文件方法或额外查询元数据、列表")

    monkeypatch.setattr(GitHubRepositoryClient, "fetch_pull_request_python_files", fetch)
    for name in (
        "fetch_repository",
        "fetch_python_file",
        "fetch_pull_request",
        "fetch_pull_request_files",
        "fetch_pull_request_python_file",
    ):
        monkeypatch.setattr(GitHubRepositoryClient, name, forbidden)
    return value


@pytest.fixture
def api_client(upstream: MockUpstream) -> Iterator[TestClient]:
    client = TestClient(app)
    try:
        with client:
            yield client
    finally:
        client.close()
        assert client.is_closed


@pytest.fixture(autouse=True)
def review_inputs(monkeypatch: pytest.MonkeyPatch, upstream: MockUpstream) -> list[str]:
    inputs: list[str] = []

    def review(code: str) -> list[ReviewIssue]:
        # 即使只审查第一个文件，也必须已经关闭整批下载的所有响应。
        assert all(response.is_closed for response in upstream.responses)
        if upstream.fetch_calls:
            assert upstream.clients and not upstream.clients[-1].is_closed
        inputs.append(code)
        return review_python(code)

    monkeypatch.setattr(main_module, "review_python", review)
    return inputs


def request_body(**changes: object) -> dict[str, object]:
    return {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "file_paths": FILE_PATHS.copy(),
        **changes,
    }


@pytest.mark.parametrize("count", [1, 2, 3])
@pytest.mark.parametrize("same_repository", [False, True])
def test_exact_batch_response_pins_source_and_preserves_order(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
    count: int,
    same_repository: bool,
) -> None:
    if same_repository:
        upstream.source_name = "Sample-Owner/Sample-Repo"
    paths = FILE_PATHS[:count]
    response = api_client.post(API_PATH, json=request_body(file_paths=paths))
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {"file_path": p, "review": {"language": "python", "issue_count": 0, "issues": []}}
            for p in paths
        ],
    }
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, paths)]
    assert review_inputs == [upstream.sources[path] for path in paths]
    assert len(upstream.requests) == count + 1
    assert [r.url.path for r in upstream.requests[1:]] == [
        f"/repos/{upstream.source_name}/contents/{p}" for p in paths
    ]
    for request in upstream.requests:
        assert request.method == "GET"
        assert request.url.scheme == "https" and request.url.host == "api.github.com"
        assert request.headers["Accept-Encoding"] == "identity"
    assert_resources_closed(upstream, clients=1, responses=count + 1)
    assert app.dependency_overrides == {}


def test_empty_unicode_and_raise_source_are_reviewed_once_without_execution(
    api_client: TestClient, upstream: MockUpstream, review_inputs: list[str]
) -> None:
    sources = ["", "# 中文\r\nvalue = '🙂'\r\n", "raise RuntimeError('RAW_SECRET')\n"]
    upstream.sources = dict(zip(FILE_PATHS, sources))
    response = api_client.post(API_PATH, json=request_body())
    assert response.status_code == 200
    assert review_inputs == sources
    assert [item["review"] for item in response.json()["files"]] == [
        {"language": "python", "issue_count": 0, "issues": []}
    ] * 3
    assert "RAW_SECRET" not in response.text
    assert_resources_closed(upstream, clients=1, responses=4)


def test_rules_and_syntax_results_remain_per_file(
    api_client: TestClient, upstream: MockUpstream, review_inputs: list[str]
) -> None:
    code = "print('first')\neval('1')\ntry:\n    pass\nexcept:\n    print('last')\n"
    upstream.sources = dict(zip(FILE_PATHS, [code, "def broken(:\n", "pass\n"]))
    response = api_client.post(API_PATH, json=request_body())
    assert response.status_code == 200
    first, second, third = [item["review"] for item in response.json()["files"]]
    assert first["issue_count"] == len(first["issues"]) == 4
    assert [(x["rule_id"], x["severity"], x["line"]) for x in first["issues"]] == [
        ("PY_PRINT", "info", 1),
        ("PY_EVAL", "error", 2),
        ("PY_BARE_EXCEPT", "warning", 5),
        ("PY_PRINT", "info", 6),
    ]
    assert second["issue_count"] == len(second["issues"]) == 1
    assert second["issues"][0]["rule_id"] == "PY_SYNTAX"
    assert second["issues"][0]["severity"] == "error"
    assert second["issues"][0]["line"] == 1
    assert third == {"language": "python", "issue_count": 0, "issues": []}
    assert review_inputs == [code, "def broken(:\n", "pass\n"]
    assert_resources_closed(upstream, clients=1, responses=4)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("repository_url", "https://github.com.evil.invalid/RAW_SECRET/repo"),
        ("repository_url", None),
        ("pull_number", True),
        ("pull_number", "42"),
        ("pull_number", 0),
        ("pull_number", 2_147_483_648),
        ("file_paths", None),
        ("file_paths", "a.py"),
        ("file_paths", []),
        ("file_paths", ["a.py", "b.py", "c.py", "d.py"]),
        ("file_paths", ["a.py", "a.py"]),
        ("file_paths", ["a.py", "../RAW_SECRET.py"]),
        ("file_paths", ["a.py", "src/示例.py"]),
        ("file_paths", ["a.py", "b.PY"]),
        ("file_paths", ["a.py", None]),
        ("file_paths", ["a.py", "\ud800.py"]),
        ("head_sha", "RAW_SECRET"),
        ("head_repository_url", "RAW_SECRET"),
        ("ref", "RAW_SECRET"),
        ("token", "RAW_SECRET"),
    ],
)
def test_invalid_input_never_fetches_or_reviews(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
    field: str,
    value: object,
) -> None:
    response = api_client.post(
        API_PATH,
        content=json.dumps(request_body(**{field: value}), ensure_ascii=True).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    details = response.json()["detail"]
    assert isinstance(details, list) and details
    assert any(issue["loc"] == ["body", field] for issue in details)
    assert all(set(issue) == {"loc", "type", "msg"} for issue in details)
    assert "RAW_SECRET" not in response.text
    assert upstream.fetch_calls == upstream.requests == review_inputs == []
    assert_resources_closed(upstream, clients=len(upstream.clients), responses=0)


@pytest.mark.parametrize("field", ["repository_url", "pull_number", "file_paths"])
def test_missing_fields_never_fetch(
    api_client: TestClient, upstream: MockUpstream, field: str
) -> None:
    body = request_body()
    del body[field]
    response = api_client.post(API_PATH, json=body)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]
    assert upstream.fetch_calls == upstream.requests == []
    assert_resources_closed(upstream, clients=len(upstream.clients), responses=0)


@pytest.mark.parametrize(("error_type", "status", "detail"), ERROR_CASES)
def test_ten_download_errors_have_fixed_sanitized_responses(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
    error_type: type[Exception],
    status: int,
    detail: str,
) -> None:
    upstream.fetch_error = error_type("RAW_SECRET")
    response = api_client.post(API_PATH, json=request_body())
    assert response.status_code == status
    assert response.json() == {"detail": detail}
    assert "RAW_SECRET" not in response.text
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert upstream.requests == review_inputs == []
    assert_resources_closed(upstream, clients=1, responses=0)


@pytest.mark.parametrize("phase", ["pr", *FILE_PATHS])
@pytest.mark.parametrize("kind", ["not-found", "read-timeout", "read-network", "close-timeout"])
def test_actual_failure_at_any_download_stage_prevents_all_review(
    api_client: TestClient, upstream: MockUpstream, review_inputs: list[str], phase: str, kind: str
) -> None:
    if kind == "not-found":
        upstream.status_overrides[phase] = 404
        status, detail = 404, "仓库、PR、提交或文件不存在或不可公开访问。"
    elif kind == "close-timeout":
        upstream.close_errors[phase] = httpx.ReadTimeout("RAW_SECRET")
        status, detail = 504, "GitHub 请求超时。"
    else:
        failure = httpx.ReadTimeout if kind == "read-timeout" else httpx.ReadError
        upstream.stream_steps[phase] = [b"{", failure("RAW_SECRET")]
        status, detail = (
            (504, "GitHub 请求超时。") if kind == "read-timeout" else (502, "GitHub 网络请求失败。")
        )
    response = api_client.post(API_PATH, json=request_body())
    assert response.status_code == status
    assert response.json() == {"detail": detail}
    assert "files" not in response.json() and "RAW_SECRET" not in response.text
    assert review_inputs == []
    assert len(upstream.fetch_calls) == 1
    count = 1 if phase == "pr" else FILE_PATHS.index(phase) + 2
    assert len(upstream.requests) == count
    assert_resources_closed(upstream, clients=1, responses=count)


@pytest.mark.parametrize("private", [False, True])
def test_unavailable_or_private_source_never_downloads_files(
    api_client: TestClient, upstream: MockUpstream, review_inputs: list[str], private: bool
) -> None:
    payload = upstream.payload("pr")
    if private:
        payload["head"]["repo"]["private"] = True
    else:
        payload["head"]["repo"] = None
    upstream.payload_overrides["pr"] = payload
    response = api_client.post(API_PATH, json=request_body())
    assert response.status_code == 422
    assert response.json() == {"detail": "PR 来源仓库不可用于公开文件审查。"}
    assert review_inputs == []
    assert len(upstream.requests) == 1
    assert_resources_closed(upstream, clients=1, responses=1)


@pytest.mark.parametrize("kind", ["too-large", "unsupported"])
def test_second_file_business_failure_returns_no_partial_results(
    api_client: TestClient, upstream: MockUpstream, review_inputs: list[str], kind: str
) -> None:
    payload = upstream.payload(FILE_PATHS[1])
    if kind == "too-large":
        payload["size"] = 20_001
        expected = "Python 文件超过大小限制，最多允许 20000 字节。"
    else:
        payload["type"] = "symlink"
        expected = "GitHub 文件类型或编码不受支持。"
    upstream.payload_overrides[FILE_PATHS[1]] = payload
    response = api_client.post(API_PATH, json=request_body())
    assert response.status_code == 422
    assert response.json() == {"detail": expected}
    assert review_inputs == []
    assert len(upstream.requests) == 3
    assert_resources_closed(upstream, clients=1, responses=3)


@pytest.mark.parametrize("error_type", [GitHubClientError, ValueError, RuntimeError])
def test_unexpected_fetch_errors_are_not_disguised(
    api_client: TestClient, upstream: MockUpstream, error_type: type[Exception]
) -> None:
    original = error_type("unexpected internal failure")
    upstream.fetch_error = original
    with pytest.raises(error_type) as error:
        api_client.post(API_PATH, json=request_body())
    assert error.value is original
    assert len(upstream.fetch_calls) == 1
    assert_resources_closed(upstream, clients=1, responses=0)


@pytest.mark.parametrize("error_type", [case[0] for case in ERROR_CASES])
@pytest.mark.parametrize("failure_index", [0, 1])
def test_reviewer_errors_are_outside_download_mapping_even_after_prior_review(
    api_client: TestClient,
    upstream: MockUpstream,
    monkeypatch: pytest.MonkeyPatch,
    error_type: type[Exception],
    failure_index: int,
) -> None:
    original = error_type("reviewer failure")
    inputs: list[str] = []

    def fail_review(code: str) -> list[ReviewIssue]:
        inputs.append(code)
        if len(inputs) == failure_index + 1:
            raise original
        return []

    monkeypatch.setattr(main_module, "review_python", fail_review)
    with pytest.raises(error_type) as error:
        api_client.post(API_PATH, json=request_body())
    assert error.value is original
    assert inputs == [upstream.sources[p] for p in FILE_PATHS[: failure_index + 1]]
    assert len(upstream.fetch_calls) == 1 and len(upstream.requests) == 4
    assert_resources_closed(upstream, clients=1, responses=4)


def test_response_validation_error_is_not_a_download_failure(
    api_client: TestClient, upstream: MockUpstream, review_inputs: list[str]
) -> None:
    upstream.fetch_result = GitHubPullRequestPythonFiles(
        "https://github.com/contributor/sample-fork",
        "invalid SHA",
        tuple(GitHubPullRequestPythonFileContent(p, "pass\n") for p in FILE_PATHS),
    )
    with pytest.raises(ValidationError) as error:
        api_client.post(API_PATH, json=request_body())
    assert error.value.errors()[0]["loc"] == ("head_sha",)
    assert review_inputs == ["pass\n"] * 3
    assert_resources_closed(upstream, clients=1, responses=0)


def test_response_assembly_is_outside_download_mapping(
    api_client: TestClient, upstream: MockUpstream, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = GitHubUpstreamError("response assembly failure")

    def fail_assembly(*_args: object, **_kwargs: object) -> NoReturn:
        raise original

    monkeypatch.setattr(main_module, "GitHubPullRequestBatchFileReviewResponse", fail_assembly)
    with pytest.raises(GitHubUpstreamError) as error:
        api_client.post(API_PATH, json=request_body())
    assert error.value is original
    assert_resources_closed(upstream, clients=1, responses=4)


@pytest.mark.parametrize("status", [200, 404])
def test_production_dependency_closes_distinct_clients_without_overrides(
    api_client: TestClient, upstream: MockUpstream, status: int
) -> None:
    if status == 404:
        upstream.status_overrides[FILE_PATHS[1]] = 404
    assert app.dependency_overrides == {}
    for count in (1, 2):
        response = api_client.post(API_PATH, json=request_body())
        assert response.status_code == status
        assert_resources_closed(
            upstream, clients=count, responses=(4 if status == 200 else 3) * count
        )
    assert upstream.clients[0] is not upstream.clients[1]
    assert app.dependency_overrides == {}


def test_health_local_review_and_wrong_method_do_not_query_github(
    api_client: TestClient, upstream: MockUpstream
) -> None:
    assert api_client.get("/health").json() == {"status": "ok"}
    response = api_client.post("/api/v1/reviews", json={"code": "pass\n"})
    assert response.status_code == 200
    assert response.json() == {"language": "python", "issue_count": 0, "issues": []}
    assert api_client.get(API_PATH).status_code == 405
    assert upstream.fetch_calls == upstream.requests == []
    assert_resources_closed(upstream, clients=0, responses=0)


def test_openapi_exposes_eight_routes_and_exact_batch_contract(api_client: TestClient) -> None:
    response = api_client.get("/openapi.json")
    assert response.status_code == 200
    document = response.json()
    assert {path: set(methods) for path, methods in document["paths"].items()} == {
        "/health": {"get"},
        "/api/v1/reviews": {"post"},
        "/api/v1/github/repository": {"post"},
        "/api/v1/github/file-review": {"post"},
        "/api/v1/github/pull-request": {"post"},
        "/api/v1/github/pull-request/files": {"post"},
        "/api/v1/github/pull-request/file-review": {"post"},
        API_PATH: {"post"},
    }
    operation = document["paths"][API_PATH]["post"]
    assert operation["requestBody"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/GitHubPullRequestBatchFileReviewRequest"
    }
    assert operation["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/GitHubPullRequestBatchFileReviewResponse"
    }
    schemas = document["components"]["schemas"]
    request = schemas["GitHubPullRequestBatchFileReviewRequest"]
    result = schemas["GitHubPullRequestBatchFileReviewResponse"]
    item = schemas["GitHubPullRequestBatchFileReviewItem"]
    for schema, fields in (
        (request, {"repository_url", "pull_number", "file_paths"}),
        (result, {"repository_url", "pull_number", "head_repository_url", "head_sha", "files"}),
        (item, {"file_path", "review"}),
    ):
        assert set(schema["properties"]) == set(schema["required"]) == fields
        assert schema["additionalProperties"] is False
    for schema, name in ((request, "file_paths"), (result, "files")):
        assert schema["properties"][name]["minItems"] == 1
        assert schema["properties"][name]["maxItems"] == 3
    assert item["properties"]["review"] == {"$ref": "#/components/schemas/ReviewResponse"}
    assert app.dependency_overrides == {}


@pytest.mark.parametrize(
    "sources",
    [
        pytest.param(
            [
                "def f(\n    items=[],\n):\n    pass\n",
                "print('before')\ndef f(options={}):\n    return options\n",
                "def f(items=None):\n    return []\n",
            ],
            id="literals",
        ),
        pytest.param(
            [
                "def f(\n    items=[item for item in ()],\n):\n    pass\n",
                "print('before')\ndef f(options={key: key for key in ()}):\n    return options\n",
                "def f(items=(item for item in ())):\n    return items\n",
            ],
            id="comprehensions",
        ),
    ],
)
def test_mutable_defaults_are_reviewed_per_file_after_all_downloads(
    api_client: TestClient, upstream: MockUpstream, review_inputs: list[str], sources: list[str]
) -> None:
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    warning = {
        "rule_id": "PY_MUTABLE_DEFAULT",
        "severity": "warning",
        "line": 2,
        "message": "可变默认参数可能在多次调用间共享状态；建议使用 None，并在函数内创建新对象。",
    }
    reviews = [
        {"language": "python", "issue_count": 1, "issues": [warning]},
        {
            "language": "python",
            "issue_count": 2,
            "issues": [
                {
                    "rule_id": "PY_PRINT",
                    "severity": "info",
                    "line": 1,
                    "message": "发现 print() 调用；请确认是否需要保留调试输出。",
                },
                warning,
            ],
        },
        {"language": "python", "issue_count": 0, "issues": []},
    ]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {"file_path": path, "review": review}
            for path, review in zip(FILE_PATHS, reviews, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert len(upstream.requests) == 4
    assert [request.url.path for request in upstream.requests[1:]] == [
        f"/repos/{upstream.source_name}/contents/{path}" for path in FILE_PATHS
    ]
    assert all(dict(request.url.params) == {"ref": HEAD_SHA} for request in upstream.requests[1:])
    assert_resources_closed(upstream, clients=1, responses=4)
    assert app.dependency_overrides == {}


def test_broad_except_pass_is_reviewed_per_file_after_all_downloads(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sources = [
        "try:\n    work()\nexcept Exception:\n    pass\n",
        "print('before')\ntry:\n    work()\nexcept BaseException:\n    pass\n",
        "try:\n    work()\nexcept:\n    pass\n",
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))
    tracked_review = main_module.review_python
    downloads_before_review: list[int] = []

    def review(code: str) -> list[ReviewIssue]:
        # 不仅检查已有响应已关闭，还要求首次审查前整批四次 GET 均已完成。
        downloads_before_review.append(len(upstream.responses))
        assert len(upstream.responses) == 4
        return tracked_review(code)

    monkeypatch.setattr(main_module, "review_python", review)

    response = api_client.post(API_PATH, json=request_body())

    message = "广泛捕获异常后直接忽略，可能掩盖错误；请确认是否需要处理或重新抛出异常。"
    reviews = [
        {
            "language": "python",
            "issue_count": 1,
            "issues": [
                {
                    "rule_id": "PY_BROAD_EXCEPT_PASS",
                    "severity": "warning",
                    "line": 3,
                    "message": message,
                }
            ],
        },
        {
            "language": "python",
            "issue_count": 2,
            "issues": [
                {
                    "rule_id": "PY_PRINT",
                    "severity": "info",
                    "line": 1,
                    "message": "发现 print() 调用；请确认是否需要保留调试输出。",
                },
                {
                    "rule_id": "PY_BROAD_EXCEPT_PASS",
                    "severity": "warning",
                    "line": 4,
                    "message": message,
                },
            ],
        },
        {
            "language": "python",
            "issue_count": 1,
            "issues": [
                {
                    "rule_id": "PY_BARE_EXCEPT",
                    "severity": "warning",
                    "line": 3,
                    "message": "避免使用裸 except:；请指定需要捕获的异常类型。",
                }
            ],
        },
    ]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {"file_path": path, "review": review}
            for path, review in zip(FILE_PATHS, reviews, strict=True)
        ],
    }
    assert review_inputs == sources
    assert downloads_before_review == [4, 4, 4]
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert len(upstream.requests) == 4
    assert [request.url.path for request in upstream.requests[1:]] == [
        f"/repos/{upstream.source_name}/contents/{path}" for path in FILE_PATHS
    ]
    assert all(dict(request.url.params) == {"ref": HEAD_SHA} for request in upstream.requests[1:])
    assert_resources_closed(upstream, clients=1, responses=4)
    assert app.dependency_overrides == {}


def test_broad_except_tuple_warnings_are_isolated_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        (
            "try:\n"
            "    work()\n"
            "except (\n"
            "    OSError, Exception, BaseException,\n"
            ") as caught:\n"
            "    pass\n"
        ),
        (
            "def run():\n"
            "    try:\n"
            "        work()\n"
            "    except* (ValueError, Exception):\n"
            "        pass\n"
            "    except* (BaseException,):\n"
            "        pass\n"
        ),
        (
            "try:\n"
            "    work()\n"
            "except (ValueError, TypeError):\n"
            "    pass\n"
            "except (OSError, Exception):\n"
            "    raise\n"
        ),
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    warning = {
        "rule_id": "PY_BROAD_EXCEPT_PASS",
        "severity": "warning",
        "message": "广泛捕获异常后直接忽略，可能掩盖错误；请确认是否需要处理或重新抛出异常。",
    }
    expected_issues = [
        [{**warning, "line": 3}],
        [{**warning, "line": 4}, {**warning, "line": 6}],
        [],
    ]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {
                "file_path": path,
                "review": {"language": "python", "issue_count": len(issues), "issues": issues},
            }
            for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert [request.url.path for request in upstream.requests] == [
        "/repos/Sample-Owner/Sample-Repo/pulls/42",
        *(f"/repos/{upstream.source_name}/contents/{path}" for path in FILE_PATHS),
    ]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_literal_identity_is_reviewed_per_file_after_all_downloads(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sources = [
        'result = (\n    value\n    is "ready"\n)\n',
        "print('before')\na is 1 is b\n",
        "a is b == 1\n",
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))
    tracked_review = main_module.review_python
    downloads_before_review: list[int] = []

    def review(code: str) -> list[ReviewIssue]:
        downloads_before_review.append(len(upstream.responses))
        assert len(upstream.responses) == 4
        assert all(response.is_closed for response in upstream.responses)
        return tracked_review(code)

    monkeypatch.setattr(main_module, "review_python", review)

    response = api_client.post(API_PATH, json=request_body())

    message = "使用 is / is not 比较字面量可能产生非预期结果；请确认是否应使用 == / !=。"
    reviews = [
        {
            "language": "python",
            "issue_count": 1,
            "issues": [
                {
                    "rule_id": "PY_LITERAL_IDENTITY",
                    "severity": "warning",
                    "line": 2,
                    "message": message,
                }
            ],
        },
        {
            "language": "python",
            "issue_count": 2,
            "issues": [
                {
                    "rule_id": "PY_PRINT",
                    "severity": "info",
                    "line": 1,
                    "message": "发现 print() 调用；请确认是否需要保留调试输出。",
                },
                {
                    "rule_id": "PY_LITERAL_IDENTITY",
                    "severity": "warning",
                    "line": 2,
                    "message": message,
                },
            ],
        },
        {"language": "python", "issue_count": 0, "issues": []},
    ]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {"file_path": path, "review": review}
            for path, review in zip(FILE_PATHS, reviews, strict=True)
        ],
    }
    assert review_inputs == sources
    assert downloads_before_review == [4, 4, 4]
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert len(upstream.requests) == 4
    assert [request.url.path for request in upstream.requests[1:]] == [
        f"/repos/{upstream.source_name}/contents/{path}" for path in FILE_PATHS
    ]
    assert all(dict(request.url.params) == {"ref": HEAD_SHA} for request in upstream.requests[1:])
    assert_resources_closed(upstream, clients=1, responses=4)
    assert app.dependency_overrides == {}


def test_duplicate_dict_string_keys_are_reviewed_per_file_after_all_downloads(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sources = [
        'settings = {\n    "timeout": 5,\n    "timeout": 30,\n}\n',
        ('print("before")\nsettings = {\n    "name": 1,\n    "name": 2,\n    "name": 3,\n}\n'),
        'settings = {"Name": 1, "name": 2}\n',
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))
    tracked_review = main_module.review_python

    def review(code: str) -> list[ReviewIssue]:
        assert len(upstream.responses) == 4
        assert all(response.is_closed for response in upstream.responses)
        return tracked_review(code)

    monkeypatch.setattr(main_module, "review_python", review)

    response = api_client.post(API_PATH, json=request_body())

    duplicate = {
        "rule_id": "PY_DUPLICATE_DICT_STRING_KEY",
        "severity": "warning",
        "message": "同一字典中的字符串键重复，后面的值会覆盖前面的值。",
    }
    reviews = [
        {"language": "python", "issue_count": 1, "issues": [{**duplicate, "line": 3}]},
        {
            "language": "python",
            "issue_count": 3,
            "issues": [
                {
                    "rule_id": "PY_PRINT",
                    "severity": "info",
                    "line": 1,
                    "message": "发现 print() 调用；请确认是否需要保留调试输出。",
                },
                {**duplicate, "line": 4},
                {**duplicate, "line": 5},
            ],
        },
        {"language": "python", "issue_count": 0, "issues": []},
    ]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {"file_path": path, "review": review}
            for path, review in zip(FILE_PATHS, reviews, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert len(upstream.requests) == 4
    assert [request.url.path for request in upstream.requests[1:]] == [
        f"/repos/{upstream.source_name}/contents/{path}" for path in FILE_PATHS
    ]
    assert all(dict(request.url.params) == {"ref": HEAD_SHA} for request in upstream.requests[1:])
    assert_resources_closed(upstream, clients=1, responses=4)
    assert app.dependency_overrides == {}


def test_finally_returns_are_reported_per_file_in_batch_review(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        "def get_result():\n    try:\n        return 1\n    finally:\n        return 2\n",
        (
            "def process():\n"
            "    try:\n"
            "        work()\n"
            "    except* ValueError:\n"
            "        handle()\n"
            "    finally:\n"
            "        return\n"
        ),
        (
            "def cleanup(ready):\n"
            "    try:\n"
            "        work()\n"
            "    finally:\n"
            "        if ready:\n"
            "            return 1\n"
        ),
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    warning = {
        "rule_id": "PY_FINALLY_RETURN",
        "severity": "warning",
        "message": "finally 中的 return 可能覆盖原返回值或抑制异常。",
    }
    reviews = [
        {"language": "python", "issue_count": 1, "issues": [{**warning, "line": 5}]},
        {"language": "python", "issue_count": 1, "issues": [{**warning, "line": 7}]},
        {"language": "python", "issue_count": 0, "issues": []},
    ]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {"file_path": path, "review": review}
            for path, review in zip(FILE_PATHS, reviews, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_finally_loop_control_is_reported_per_file_in_batch_review(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        "for item in items:\n    try:\n        work(item)\n    finally:\n        break\n",
        (
            "for item in items:\n"
            "    try:\n"
            "        work(item)\n"
            "    except* ValueError:\n"
            "        handle()\n"
            "    finally:\n"
            "        continue\n"
        ),
        "try:\n    work()\nfinally:\n    for item in items:\n        break\n",
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    warning = {
        "rule_id": "PY_FINALLY_LOOP_CONTROL",
        "severity": "warning",
        "message": "finally 中的 break 或 continue 可能让异常无法继续向外传播。",
    }
    expected_issues = [[{**warning, "line": 5}], [{**warning, "line": 7}], []]
    assert response.status_code == 200
    assert response.json()["files"] == [
        {
            "file_path": path,
            "review": {"language": "python", "issue_count": len(issues), "issues": issues},
        }
        for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
    ]
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_except_boolean_operator_is_reported_per_file_in_batch_review(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        "try:\n    work()\nexcept ValueError or TypeError:\n    recover()\n",
        (
            "def process():\n"
            "    try:\n"
            "        work()\n"
            "    except* (\n"
            "        ValueError\n"
            "        and TypeError\n"
            "    ):\n"
            "        recover()\n"
        ),
        "try:\n    work()\nexcept (ValueError, TypeError):\n    recover()\n",
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    warning = {
        "rule_id": "PY_EXCEPT_BOOLEAN_OPERATOR",
        "severity": "warning",
        "message": "异常类型中的布尔表达式会先求值。若要捕获多个异常类型，请使用元组。",
    }
    expected_issues = [[{**warning, "line": 3}], [{**warning, "line": 4}], []]
    assert response.status_code == 200
    assert response.json()["files"] == [
        {
            "file_path": path,
            "review": {"language": "python", "issue_count": len(issues), "issues": issues},
        }
        for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
    ]
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_assert_tuple_is_reported_per_file_in_batch_review(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        'assert (ready, "not ready")\n',
        "def verify(checks, ready):\n"
        "    prepare()\n"
        "    assert (\n"
        "        *checks,\n"
        "        ready,\n"
        "    )\n",
        'assert ready, "not ready"\nassert (*checks,)\n',
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    warning = {
        "rule_id": "PY_ASSERT_TUPLE",
        "severity": "warning",
        "message": "非空元组作为断言条件时总为真。若要附加错误消息，请写成 assert 条件, 消息。",
    }
    expected_issues = [[{**warning, "line": 1}], [{**warning, "line": 3}], []]
    assert response.status_code == 200
    assert response.json()["files"] == [
        {
            "file_path": path,
            "review": {"language": "python", "issue_count": len(issues), "issues": issues},
        }
        for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
    ]
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_raise_literal_is_reported_per_file_in_batch_review(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        'raise "bad input"\n',
        "def fail():\n    prepare()\n    raise (\n        None\n    ) from None\n",
        'try:\n    raise ValueError("bad input") from None\nexcept ValueError:\n    raise\n',
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    error = {
        "rule_id": "PY_RAISE_LITERAL",
        "severity": "error",
        "message": 'raise 不能抛出常量字面量，请使用异常类或异常实例，例如 ValueError("错误说明")。',
    }
    expected_issues = [[{**error, "line": 1}], [{**error, "line": 3}], []]
    assert response.status_code == 200
    assert response.json()["files"] == [
        {
            "file_path": path,
            "review": {"language": "python", "issue_count": len(issues), "issues": issues},
        }
        for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
    ]
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_signed_raise_numbers_are_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        "raise -1\n",
        "def fail():\n    raise (\n        +\n        2.5\n    ) from None\nraise -3j\n",
        "raise ValueError(-1) from None\nraise -number\n",
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    literal = {
        "rule_id": "PY_RAISE_LITERAL",
        "severity": "error",
        "message": 'raise 不能抛出常量字面量，请使用异常类或异常实例，例如 ValueError("错误说明")。',
    }
    expected_issues = [
        [{**literal, "line": 1}],
        [{**literal, "line": 2}, {**literal, "line": 6}],
        [],
    ]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {
                "file_path": path,
                "review": {"language": "python", "issue_count": len(issues), "issues": issues},
            }
            for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert [request.url.path for request in upstream.requests] == [
        "/repos/Sample-Owner/Sample-Repo/pulls/42",
        *(f"/repos/{upstream.source_name}/contents/{path}" for path in FILE_PATHS),
    ]
    assert_resources_closed(upstream, clients=1, responses=4)


@pytest.mark.parametrize(
    ("sources", "message"),
    [
        pytest.param(
            [
                'prepare()\nraise (\n    [ValueError("bad input")]\n) from None\n',
                "def fail():\n    raise (ValueError, LookupError)\n",
                'raise ValueError("bad input") from None\n',
            ],
            "raise 不能直接抛出列表、元组、字典或集合字面量，请使用异常类或异常实例。",
            id="literals",
        ),
        pytest.param(
            [
                "prepare()\nraise (\n    [error for error in errors]\n) from None\n",
                "def fail():\n    raise {error: error for error in errors}\n",
                "raise ValueError([error for error in errors]) from None\n",
            ],
            "raise 不能直接抛出列表、字典或集合推导式，请使用异常类或异常实例。",
            id="comprehensions",
        ),
    ],
)
def test_raised_container_is_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
    sources: list[str],
    message: str,
) -> None:
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    issue = {
        "rule_id": "PY_RAISE_CONTAINER_LITERAL",
        "severity": "error",
        "message": message,
    }
    expected_issues = [[{**issue, "line": 3}], [{**issue, "line": 2}], []]
    assert response.status_code == 200
    assert response.json()["files"] == [
        {
            "file_path": path,
            "review": {"language": "python", "issue_count": len(issues), "issues": issues},
        }
        for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
    ]
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_raised_generator_expression_is_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        "raise (error for error in errors)\n",
        "raise (\n    (error for error in errors)\n) from None\n",
        "raise ValueError(error for error in errors)\n",
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    issue = {
        "rule_id": "PY_RAISE_GENERATOR_EXPRESSION",
        "severity": "error",
        "message": "raise 不能直接抛出生成器表达式，请使用异常类或异常实例。",
    }
    expected_issues = [[{**issue, "line": 1}], [{**issue, "line": 2}], []]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {
                "file_path": path,
                "review": {"language": "python", "issue_count": len(issues), "issues": issues},
            }
            for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_raised_fstring_is_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        'prepare()\nraise (\n    f"bad input: {value}"\n) from None\n',
        'raise f"bad input" from []\n',
        'raise ValueError(f"bad input: {value}")\n',
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    fstring_issue = {
        "rule_id": "PY_RAISE_FSTRING",
        "severity": "error",
        "message": "raise 不能直接抛出 f-string，请将字符串作为异常实例的消息。",
    }
    container_cause_issue = {
        "rule_id": "PY_RAISE_CAUSE_CONTAINER_LITERAL",
        "severity": "error",
        "line": 1,
        "message": "raise from 的异常原因不能使用列表、元组、字典或集合字面量，请使用异常类、异常实例或 None。",
    }
    expected_issues = [
        [{**fstring_issue, "line": 3}],
        [{**fstring_issue, "line": 1}, container_cause_issue],
        [],
    ]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {
                "file_path": path,
                "review": {"language": "python", "issue_count": len(issues), "issues": issues},
            }
            for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_raise_cause_literal_is_reported_per_file_in_batch_review(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        'raise ValueError() from "cause"\n',
        'def fail():\n    raise "bad input" from (\n        0\n    )\n',
        'raise ValueError("bad input") from None\n',
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    cause_error = {
        "rule_id": "PY_RAISE_CAUSE_LITERAL",
        "severity": "error",
        "message": "raise from 的异常原因必须是异常类、异常实例或 None，不能使用其他常量字面量。",
    }
    exception_error = {
        "rule_id": "PY_RAISE_LITERAL",
        "severity": "error",
        "line": 2,
        "message": 'raise 不能抛出常量字面量，请使用异常类或异常实例，例如 ValueError("错误说明")。',
    }
    expected_issues = [
        [{**cause_error, "line": 1}],
        [exception_error, {**cause_error, "line": 3}],
        [],
    ]
    assert response.status_code == 200
    assert response.json()["files"] == [
        {
            "file_path": path,
            "review": {"language": "python", "issue_count": len(issues), "issues": issues},
        }
        for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
    ]
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_signed_raise_causes_are_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        "raise ValueError() from -1\n",
        "def fail():\n    raise RuntimeError() from (\n        +\n        2.5\n    )\n"
        "raise Exception() from -3j\n",
        "raise ValueError(-1) from None\n"
        "raise RuntimeError() from LookupError(-1)\n"
        "raise Exception() from -number\n",
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    cause_error = {
        "rule_id": "PY_RAISE_CAUSE_LITERAL",
        "severity": "error",
        "message": "raise from 的异常原因必须是异常类、异常实例或 None，不能使用其他常量字面量。",
    }
    expected_issues = [
        [{**cause_error, "line": 1}],
        [{**cause_error, "line": 3}, {**cause_error, "line": 6}],
        [],
    ]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {
                "file_path": path,
                "review": {"language": "python", "issue_count": len(issues), "issues": issues},
            }
            for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert [request.url.path for request in upstream.requests] == [
        "/repos/Sample-Owner/Sample-Repo/pulls/42",
        *(f"/repos/{upstream.source_name}/contents/{path}" for path in FILE_PATHS),
    ]
    assert_resources_closed(upstream, clients=1, responses=4)


@pytest.mark.parametrize(
    ("sources", "message"),
    [
        pytest.param(
            [
                'prepare()\nraise ValueError() from (\n    {"cause": LookupError()}\n)\n',
                "def fail():\n    raise ValueError() from (LookupError, TypeError)\n",
                'raise ValueError() from LookupError("cause")\n',
            ],
            "raise from 的异常原因不能使用列表、元组、字典或集合字面量，请使用异常类、异常实例或 None。",
            id="literals",
        ),
        pytest.param(
            [
                "prepare()\nraise ValueError() from (\n    [cause for cause in causes]\n)\n",
                "def fail():\n    raise ValueError() from {cause for cause in causes}\n",
                "raise ValueError() from LookupError([cause for cause in causes])\n",
            ],
            "raise from 的异常原因不能使用列表、字典或集合推导式，请使用异常类、异常实例或 None。",
            id="comprehensions",
        ),
    ],
)
def test_raise_cause_container_literal_is_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
    sources: list[str],
    message: str,
) -> None:
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    issue = {
        "rule_id": "PY_RAISE_CAUSE_CONTAINER_LITERAL",
        "severity": "error",
        "message": message,
    }
    expected_issues = [[{**issue, "line": 3}], [{**issue, "line": 2}], []]
    assert response.status_code == 200
    assert response.json()["files"] == [
        {
            "file_path": path,
            "review": {"language": "python", "issue_count": len(issues), "issues": issues},
        }
        for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
    ]
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_raise_cause_generator_expression_is_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        "prepare()\nraise ValueError() from (\n    (cause for cause in causes)\n)\n",
        "raise (error for error in errors) from (cause for cause in causes)\n",
        "raise ValueError() from LookupError(cause for cause in causes)\n",
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    cause_issue = {
        "rule_id": "PY_RAISE_CAUSE_GENERATOR_EXPRESSION",
        "severity": "error",
        "message": "raise from 的异常原因不能使用生成器表达式，请使用异常类、异常实例或 None。",
    }
    raised_issue = {
        "rule_id": "PY_RAISE_GENERATOR_EXPRESSION",
        "severity": "error",
        "line": 1,
        "message": "raise 不能直接抛出生成器表达式，请使用异常类或异常实例。",
    }
    expected_issues = [[{**cause_issue, "line": 3}], [raised_issue, {**cause_issue, "line": 1}], []]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {
                "file_path": path,
                "review": {"language": "python", "issue_count": len(issues), "issues": issues},
            }
            for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_raise_cause_fstring_is_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        'prepare()\nraise ValueError() from (\n    f"cause: {value}"\n)\n',
        'raise f"raised: {value}" from f"cause"\n',
        'raise ValueError() from LookupError(f"cause: {value}")\n',
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    cause_issue = {
        "rule_id": "PY_RAISE_CAUSE_FSTRING",
        "severity": "error",
        "message": "raise from 的异常原因不能使用 f-string，请使用异常类、异常实例或 None。",
    }
    raised_issue = {
        "rule_id": "PY_RAISE_FSTRING",
        "severity": "error",
        "line": 1,
        "message": "raise 不能直接抛出 f-string，请将字符串作为异常实例的消息。",
    }
    expected_issues = [[{**cause_issue, "line": 3}], [raised_issue, {**cause_issue, "line": 1}], []]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {
                "file_path": path,
                "review": {"language": "python", "issue_count": len(issues), "issues": issues},
            }
            for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


@pytest.mark.parametrize(
    ("sources", "expected_lines"),
    [
        pytest.param(
            [
                'try:\n    work()\nexcept f"kind: {value}":\n    recover()\n',
                'try:\n    work()\nexcept* (\n    f"kind: {value}"\n):\n    recover()\n',
                'try:\n    work()\nexcept (ValueError, TypeError):\n    recover(f"kind: {value}")\n',
            ],
            [[3], [4], []],
            id="direct",
        ),
        pytest.param(
            [
                (
                    "try:\n    work()\nexcept (\n"
                    "    ValueError,\n"
                    '    f"first: {value}",\n'
                    '    f"second",\n'
                    "):\n    recover()\n"
                ),
                'try:\n    work()\nexcept* (f"kind: {value}",):\n    recover()\n',
                (
                    "try:\n    work()\n"
                    'except (resolve(f"kind: {value}"), (ValueError, f"nested")):\n'
                    "    recover()\n"
                ),
            ],
            [[5, 6], [3], []],
            id="tuple",
        ),
    ],
)
def test_except_fstring_is_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
    sources: list[str],
    expected_lines: list[list[int]],
) -> None:
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    issue = {
        "rule_id": "PY_EXCEPT_FSTRING",
        "severity": "error",
        "message": "except 或 except* 不能使用 f-string 作为异常类型，请使用异常类或异常类元组。",
    }
    expected_issues = [[{**issue, "line": line} for line in lines] for lines in expected_lines]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {
                "file_path": path,
                "review": {"language": "python", "issue_count": len(issues), "issues": issues},
            }
            for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_except_literal_is_reported_per_file_in_batch_review(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        "try:\n    work()\nexcept None:\n    recover()\n",
        'try:\n    work()\nexcept* (\n    "error"\n):\n    recover()\n',
        "try:\n    work()\nexcept* (ValueError, TypeError):\n    recover()\n",
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    literal_error = {
        "rule_id": "PY_EXCEPT_LITERAL",
        "severity": "error",
        "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。",
    }
    expected_issues = [[{**literal_error, "line": 3}], [{**literal_error, "line": 4}], []]
    assert response.status_code == 200
    assert response.json()["files"] == [
        {
            "file_path": path,
            "review": {"language": "python", "issue_count": len(issues), "issues": issues},
        }
        for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
    ]
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_except_tuple_literal_reports_each_issue_in_its_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        'try:\n    work()\nexcept (\n    ValueError,\n    None,\n    "error",\n):\n    recover()\n',
        "try:\n    work()\nexcept* (LookupError, 0):\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, TypeError):\n    recover()\n",
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    issue = {
        "rule_id": "PY_EXCEPT_LITERAL",
        "severity": "error",
        "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。",
    }
    expected_issues = [[{**issue, "line": 5}, {**issue, "line": 6}], [{**issue, "line": 3}], []]
    assert response.status_code == 200
    assert response.json()["files"] == [
        {
            "file_path": path,
            "review": {"language": "python", "issue_count": len(issues), "issues": issues},
        }
        for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
    ]
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


@pytest.mark.parametrize(
    ("sources", "expression_kind"),
    [
        pytest.param(
            [
                "try:\n    work()\nexcept (\n    [ValueError, TypeError]\n):\n    recover()\n",
                'try:\n    work()\nexcept* {"error": LookupError}:\n    recover()\n',
                "try:\n    work()\nexcept (ValueError, TypeError):\n    recover()\n",
            ],
            "字面量",
            id="literals",
        ),
        pytest.param(
            [
                "try:\n    work()\nexcept (\n    [kind for kind in kinds]\n):\n    recover()\n",
                "try:\n    work()\nexcept* {kind: kind for kind in kinds}:\n    recover()\n",
                "try:\n    work()\nexcept (ValueError, TypeError):\n    recover()\n",
            ],
            "推导式",
            id="comprehensions",
        ),
    ],
)
def test_except_container_is_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
    sources: list[str],
    expression_kind: str,
) -> None:
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    issue = {
        "rule_id": "PY_EXCEPT_CONTAINER_LITERAL",
        "severity": "error",
        "message": f"except 或 except* 不能使用列表、字典或集合{expression_kind}作为异常类型。捕获多个异常类时请使用元组。",
    }
    expected_issues = [[{**issue, "line": 4}], [{**issue, "line": 3}], []]
    assert response.status_code == 200
    assert response.json()["files"] == [
        {
            "file_path": path,
            "review": {"language": "python", "issue_count": len(issues), "issues": issues},
        }
        for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
    ]
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_except_tuple_containers_are_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        (
            "try:\n"
            "    work()\n"
            "except (\n"
            "    {ValueError},\n"
            "    {\n"
            "        key: kind for key, kind in pairs\n"
            "    },\n"
            "):\n"
            "    recover()\n"
        ),
        "try:\n    work()\nexcept* ([kind for kind in kinds],):\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, resolve([TypeError]), *[OSError]):\n    recover()\n",
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    literal = {
        "rule_id": "PY_EXCEPT_CONTAINER_LITERAL",
        "severity": "error",
        "message": "except 或 except* 不能使用列表、字典或集合字面量作为异常类型。捕获多个异常类时请使用元组。",
    }
    comprehension = {
        "rule_id": "PY_EXCEPT_CONTAINER_LITERAL",
        "severity": "error",
        "message": "except 或 except* 不能使用列表、字典或集合推导式作为异常类型。捕获多个异常类时请使用元组。",
    }
    expected_issues = [
        [{**literal, "line": 4}, {**comprehension, "line": 5}],
        [{**comprehension, "line": 3}],
        [],
    ]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {
                "file_path": path,
                "review": {"language": "python", "issue_count": len(issues), "issues": issues},
            }
            for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_except_generator_expression_is_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        "try:\n    work()\nexcept (kind for kind in kinds):\n    recover()\n",
        "try:\n    work()\nexcept* (\n    (kind for kind in kinds)\n):\n    recover()\n",
        "try:\n    work()\nexcept tuple(kind for kind in kinds):\n    recover()\n",
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    issue = {
        "rule_id": "PY_EXCEPT_GENERATOR_EXPRESSION",
        "severity": "error",
        "message": "except 或 except* 不能使用生成器表达式作为异常类型。捕获多个异常类时请使用元组。",
    }
    expected_issues = [[{**issue, "line": 3}], [{**issue, "line": 4}], []]
    assert response.status_code == 200
    assert response.json()["files"] == [
        {
            "file_path": path,
            "review": {"language": "python", "issue_count": len(issues), "issues": issues},
        }
        for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
    ]
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert [request.url.path for request in upstream.requests[1:]] == [
        f"/repos/{upstream.source_name}/contents/{path}" for path in FILE_PATHS
    ]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_except_tuple_generators_are_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        (
            "try:\n"
            "    work()\n"
            "except (\n"
            "    ValueError, (kind for kind in first),\n"
            "    (\n"
            "        kind for kind in second\n"
            "    ),\n"
            "):\n"
            "    recover()\n"
        ),
        "try:\n    work()\nexcept* ((kind for kind in kinds),):\n    recover()\n",
        (
            "try:\n"
            "    work()\n"
            "except (ValueError, resolve(k for k in kinds), *(e for e in errors)):\n"
            "    recover()\n"
        ),
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    generator = {
        "rule_id": "PY_EXCEPT_GENERATOR_EXPRESSION",
        "severity": "error",
        "message": "except 或 except* 不能使用生成器表达式作为异常类型。捕获多个异常类时请使用元组。",
    }
    expected_issues = [
        [{**generator, "line": 4}, {**generator, "line": 5}],
        [{**generator, "line": 3}],
        [],
    ]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {
                "file_path": path,
                "review": {"language": "python", "issue_count": len(issues), "issues": issues},
            }
            for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert [request.url.path for request in upstream.requests] == [
        "/repos/Sample-Owner/Sample-Repo/pulls/42",
        *(f"/repos/{upstream.source_name}/contents/{path}" for path in FILE_PATHS),
    ]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_except_tuple_boolean_operators_are_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        (
            "try:\n"
            "    work()\n"
            "except (\n"
            "    ValueError or TypeError,\n"
            "    (\n"
            "        KeyError\n"
            "        and LookupError\n"
            "    ),\n"
            "):\n"
            "    recover()\n"
        ),
        "try:\n    work()\nexcept* (OSError and (TypeError or ValueError),):\n    recover()\n",
        (
            "try:\n"
            "    work()\n"
            "except (ValueError, (A or B, C), choose(D and E), *(first or second)):\n"
            "    recover()\n"
        ),
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    warning = {
        "rule_id": "PY_EXCEPT_BOOLEAN_OPERATOR",
        "severity": "warning",
        "message": "异常类型元组中的布尔表达式只会返回其中一个值。若要捕获多个异常类型，请用逗号分隔。",
    }
    expected_issues = [
        [{**warning, "line": 4}, {**warning, "line": 6}],
        [{**warning, "line": 3}],
        [],
    ]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {
                "file_path": path,
                "review": {"language": "python", "issue_count": len(issues), "issues": issues},
            }
            for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert [request.url.path for request in upstream.requests] == [
        "/repos/Sample-Owner/Sample-Repo/pulls/42",
        *(f"/repos/{upstream.source_name}/contents/{path}" for path in FILE_PATHS),
    ]
    assert_resources_closed(upstream, clients=1, responses=4)


def test_signed_except_numbers_are_reported_per_pr_file(
    api_client: TestClient,
    upstream: MockUpstream,
    review_inputs: list[str],
) -> None:
    sources = [
        "try:\n    work()\nexcept -1:\n    recover()\n",
        "try:\n    work()\nexcept* (\n    ValueError, +2,\n    -\n    3j,\n):\n    recover()\n",
        "try:\n    work()\nexcept (ValueError, resolve(-1)):\n    recover(+2)\n",
    ]
    upstream.sources = dict(zip(FILE_PATHS, sources, strict=True))

    response = api_client.post(API_PATH, json=request_body())

    literal = {
        "rule_id": "PY_EXCEPT_LITERAL",
        "severity": "error",
        "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。",
    }
    expected_issues = [
        [{**literal, "line": 3}],
        [{**literal, "line": 4}, {**literal, "line": 5}],
        [],
    ]
    assert response.status_code == 200
    assert response.json() == {
        "repository_url": REPOSITORY_URL,
        "pull_number": 42,
        "head_repository_url": f"https://github.com/{upstream.source_name}",
        "head_sha": HEAD_SHA,
        "files": [
            {
                "file_path": path,
                "review": {"language": "python", "issue_count": len(issues), "issues": issues},
            }
            for path, issues in zip(FILE_PATHS, expected_issues, strict=True)
        ],
    }
    assert review_inputs == sources
    assert upstream.fetch_calls == [(REPOSITORY_URL, 42, FILE_PATHS)]
    assert [request.url.path for request in upstream.requests] == [
        "/repos/Sample-Owner/Sample-Repo/pulls/42",
        *(f"/repos/{upstream.source_name}/contents/{path}" for path in FILE_PATHS),
    ]
    assert_resources_closed(upstream, clients=1, responses=4)
