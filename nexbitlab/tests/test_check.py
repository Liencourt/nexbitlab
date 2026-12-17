"""Testes de check no processo protegido: injeção, configuração e falhas (A2–A4)."""

import json
import socket
from pathlib import Path
from typing import Any

import pytest

from nexbitlab import cli
from nexbitlab.adapters.mock import MOCK_RESPONSE, MockAdapter
from nexbitlab.core.models import Division, ModelRequest, ModelResponse

SENSITIVE_MARKER = "SYNTHETIC-SECRET-MARKER"
CHECK_RETAIL = ["check", "--division", "retail"]


class StubAdapter:
    """Registra as entradas e devolve ou lança o resultado configurado."""

    def __init__(self, outcome: Any = MOCK_RESPONSE) -> None:
        self.outcome = outcome
        self.requests: list[ModelRequest] = []

    def generate(self, request: ModelRequest) -> ModelResponse:
        self.requests.append(request)
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        return self.outcome  # type: ignore[no-any-return]


class PromptLeakingAdapter:
    """Falha com uma mensagem que contém a entrada recebida."""

    def generate(self, request: ModelRequest) -> ModelResponse:
        raise RuntimeError(f"{SENSITIVE_MARKER} {request.prompt}")


class NetworkAdapter:
    """Tenta uma conexão e trata ou propaga a recusa."""

    def __init__(self, *, handles_error: bool) -> None:
        self.handles_error = handles_error

    def generate(self, request: ModelRequest) -> ModelResponse:
        try:
            with socket.socket() as client:
                client.connect(("127.0.0.1", 9))
        except OSError:
            if not self.handles_error:
                raise
        return MOCK_RESPONSE


def assert_sanitized_failure(capsys: pytest.CaptureFixture[str]) -> None:
    captured = capsys.readouterr()
    assert captured.out == ""
    assert len(captured.err.splitlines()) == 1
    assert captured.err.startswith("nexbitlab: ")
    assert SENSITIVE_MARKER not in captured.err
    assert cli.SYNTHETIC_PROMPT not in captured.err


@pytest.mark.parametrize("division", list(Division))
def test_default_adapter_is_deterministic(
    capsys: pytest.CaptureFixture[str], division: Division
) -> None:
    outputs = []
    for _ in range(2):
        assert cli.main(["check", "--division", division.value]) == 0
        outputs.append(capsys.readouterr())

    assert outputs[0] == outputs[1]
    assert outputs[0].err == ""
    result = json.loads(outputs[0].out)
    assert result["division"] == division.value
    assert result["simulated"] is True
    assert result["cost_usd"] == 0


def test_injected_adapter_receives_request_and_defines_output(
    capsys: pytest.CaptureFixture[str],
) -> None:
    response = ModelResponse(
        model_ref="synthetic-model",
        model_version="test",
        simulated=True,
        cost_usd=0.0,
        text="ação\n✓",
    )
    adapter = StubAdapter(response)

    assert cli.main(CHECK_RETAIL, adapter=adapter) == 0

    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out.isascii()
    assert len(captured.out.splitlines()) == 1
    assert json.loads(captured.out) == {"division": "retail", **response.model_dump()}
    assert adapter.requests == [
        ModelRequest(division=Division.RETAIL, prompt=cli.SYNTHETIC_PROMPT)
    ]


@pytest.mark.parametrize(
    "arguments",
    [
        ["check"],
        ["check", "--division"],
        ["check", "--division", ""],
        ["check", "--division", SENSITIVE_MARKER],
        ["check", "--division", "RETAIL"],
        ["check", "--division", "retail "],
        ["check", "--div", "retail"],
        [*CHECK_RETAIL, SENSITIVE_MARKER],
        [*CHECK_RETAIL, f"--{SENSITIVE_MARKER}"],
        [*CHECK_RETAIL, "--config"],
    ],
)
def test_invalid_usage_never_reaches_adapter(
    capsys: pytest.CaptureFixture[str], arguments: list[str]
) -> None:
    adapter = StubAdapter()

    with pytest.raises(SystemExit) as caught:
        cli.main(arguments, adapter=adapter)

    assert caught.value.code == 2
    assert_sanitized_failure(capsys)
    assert adapter.requests == []


@pytest.mark.parametrize(
    "content",
    [
        "",
        'provider = "mock"',
        "timeout_seconds = 1",
        "timeout_seconds = 60",
    ],
)
def test_valid_config_is_accepted(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, content: str
) -> None:
    path = tmp_path / "config.toml"
    path.write_text(content, encoding="utf-8")

    assert cli.main([*CHECK_RETAIL, "--config", str(path)]) == 0
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize(
    "content",
    [
        b"timeout_seconds = 0",
        b"timeout_seconds = 61",
        f'timeout_seconds = "{SENSITIVE_MARKER}"'.encode(),
        f'provider = "{SENSITIVE_MARKER}'.encode(),
        f'{SENSITIVE_MARKER} = "{SENSITIVE_MARKER}"'.encode(),
        b'provider = "openai"',
        b"\xef\xbb\xbftimeout_seconds = 60",
        None,
    ],
    ids=[
        "below-limit",
        "above-limit",
        "text-timeout",
        "malformed",
        "extra-key",
        "real-provider",
        "utf8-bom",
        "missing-file",
    ],
)
def test_invalid_config_never_reaches_adapter(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, content: bytes | None
) -> None:
    path = tmp_path / f"{SENSITIVE_MARKER}.toml"
    if content is not None:
        path.write_bytes(content)
    adapter = StubAdapter()

    assert cli.main([*CHECK_RETAIL, "--config", str(path)], adapter=adapter) == 2
    assert_sanitized_failure(capsys)
    assert adapter.requests == []


@pytest.mark.parametrize(
    "adapter",
    [
        PromptLeakingAdapter(),
        StubAdapter(SystemExit(0)),
        StubAdapter(SystemExit(SENSITIVE_MARKER)),
        StubAdapter(None),
        StubAdapter(MOCK_RESPONSE.model_dump()),
        StubAdapter(ModelResponse.model_construct(text=SENSITIVE_MARKER)),
        StubAdapter(MOCK_RESPONSE.model_copy(update={"cost_usd": -1.0})),
    ],
    ids=[
        "exception-with-prompt",
        "system-exit-zero",
        "system-exit-message",
        "none",
        "mapping",
        "missing-fields",
        "negative-cost",
    ],
)
def test_adapter_failure_returns_one(
    capsys: pytest.CaptureFixture[str], adapter: StubAdapter | PromptLeakingAdapter
) -> None:
    assert cli.main(CHECK_RETAIL, adapter=adapter) == 1
    assert_sanitized_failure(capsys)


def test_invalid_internal_prompt_returns_one_without_calling_adapter(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cli, "SYNTHETIC_PROMPT", " ")
    adapter = StubAdapter()

    assert cli.main(CHECK_RETAIL, adapter=adapter) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "nexbitlab: falha interna na verificação.\n"
    assert adapter.requests == []


def test_unexpected_internal_failure_returns_one(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(path: Path | None) -> None:
        raise RuntimeError(SENSITIVE_MARKER)

    monkeypatch.setattr(cli, "load_config", fail)

    assert cli.main(CHECK_RETAIL, adapter=MockAdapter()) == 1
    assert_sanitized_failure(capsys)


@pytest.mark.parametrize(
    ("handles_error", "expected_code"),
    [(True, 0), (False, 1)],
    ids=["handled", "propagated"],
)
def test_network_attempt_by_adapter_is_recorded(
    network_attempts: list[str], handles_error: bool, expected_code: int
) -> None:
    adapter = NetworkAdapter(handles_error=handles_error)

    assert cli.main(CHECK_RETAIL, adapter=adapter) == expected_code
    assert network_attempts == ["connect"]
    network_attempts.clear()
