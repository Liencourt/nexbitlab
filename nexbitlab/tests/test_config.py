"""Testes da configuração: padrões, limites e recusas sanitizadas (A3)."""

import traceback
from pathlib import Path

import pytest
from pydantic import ValidationError

from nexbitlab.core.config import AppConfig, ConfigError, load_config

SENSITIVE_MARKER = "SYNTHETIC-SECRET-MARKER"


def write_config(directory: Path, content: str | bytes) -> Path:
    path = directory / "config.toml"
    path.write_bytes(content.encode() if isinstance(content, str) else content)
    return path


def assert_rejected_without_leak(path: Path) -> None:
    with pytest.raises(ConfigError) as caught:
        load_config(path)

    printed = "".join(traceback.format_exception(caught.value))
    assert SENSITIVE_MARKER not in printed
    assert str(path) not in str(caught.value)


def test_defaults_without_file() -> None:
    assert load_config() == AppConfig(provider="mock", timeout_seconds=10)


@pytest.mark.parametrize(
    ("content", "expected_timeout"),
    [
        ("", 10),
        ('provider = "mock"', 10),
        ("timeout_seconds = 1", 1),
        ("timeout_seconds = 60", 60),
        ('provider = "mock"\ntimeout_seconds = 25', 25),
    ],
    ids=["empty", "provider-only", "lower-limit", "upper-limit", "complete"],
)
def test_valid_file(tmp_path: Path, content: str, expected_timeout: int) -> None:
    config = load_config(write_config(tmp_path, content))

    assert config.provider == "mock"
    assert config.timeout_seconds == expected_timeout


@pytest.mark.parametrize(
    "content",
    [
        "timeout_seconds = 0",
        "timeout_seconds = 61",
        "timeout_seconds = -1",
        'timeout_seconds = "10"',
        f'timeout_seconds = "{SENSITIVE_MARKER}"',
        "timeout_seconds = 10.0",
        "timeout_seconds = true",
        f'api_key = "{SENSITIVE_MARKER}"',
        f"{SENSITIVE_MARKER} = 1",
        f'provider = "{SENSITIVE_MARKER}"',
        'provider = "openai"',
        'provider = "MOCK"',
        'provider = ["mock"]',
    ],
)
def test_invalid_values_are_rejected(tmp_path: Path, content: str) -> None:
    assert_rejected_without_leak(write_config(tmp_path, content))


@pytest.mark.parametrize(
    "content",
    [
        f'provider = "{SENSITIVE_MARKER}',
        f"{SENSITIVE_MARKER}",
        'provider = "mock"\nprovider = "mock"',
        b'provider = "\xff\xfe"',
        "timeout_seconds = " + "[" * 100_000,
    ],
    ids=["open-string", "loose-text", "duplicate-key", "not-utf8", "deep-nesting"],
)
def test_malformed_file_is_rejected(tmp_path: Path, content: str | bytes) -> None:
    assert_rejected_without_leak(write_config(tmp_path, content))


def test_missing_file_is_rejected(tmp_path: Path) -> None:
    assert_rejected_without_leak(tmp_path / f"{SENSITIVE_MARKER}.toml")


def test_directory_is_rejected(tmp_path: Path) -> None:
    assert_rejected_without_leak(tmp_path)


def test_config_is_immutable() -> None:
    config = load_config()

    with pytest.raises(ValidationError):
        config.timeout_seconds = 20
