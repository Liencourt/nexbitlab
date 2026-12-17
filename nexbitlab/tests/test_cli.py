"""Testes de processo da CLI instalada: ajuda, versão, uso inválido e check."""

import json
import os
import shutil
import subprocess
import sys
import sysconfig
import tomllib
from importlib.metadata import version
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SENSITIVE_MARKER = "SYNTHETIC-SECRET-MARKER"


def run_cli(*arguments: str) -> subprocess.CompletedProcess[str]:
    """Executa o comando instalado no mesmo ambiente virtual dos testes."""
    executable = shutil.which("nexbitlab", path=sysconfig.get_path("scripts"))
    assert executable is not None, "instale o pacote local antes de executar os testes"
    result = subprocess.run(
        [executable, *arguments],
        capture_output=True,
        check=False,
        encoding="utf-8",
        env={**os.environ, "PYTHONUTF8": "1"},
        timeout=30,
    )
    # Sem esta confirmação, a ausência de tentativas de rede não provaria nada.
    network_log = Path(os.environ["NEXBITLAB_TEST_NETWORK_LOG"])
    assert "guard-active" in network_log.read_text(encoding="utf-8")
    return result


@pytest.mark.parametrize("option", ["-h", "--help"])
def test_help_succeeds_and_lists_check(option: str) -> None:
    result = run_cli(option)

    assert result.returncode == 0
    assert "check" in result.stdout
    assert "--version" in result.stdout
    assert result.stderr == ""


def test_version_matches_metadata_and_project_file() -> None:
    project = tomllib.loads(
        (PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    )
    declared_version = project["project"]["version"]

    result = run_cli("--version")

    assert result.returncode == 0
    assert version("nexbitlab") == declared_version
    assert result.stdout.strip() == f"nexbitlab {declared_version}"
    assert result.stderr == ""


@pytest.mark.parametrize(
    "arguments",
    [
        (),
        (f"--{SENSITIVE_MARKER}",),
        (SENSITIVE_MARKER,),
        ("check", SENSITIVE_MARKER),
        ("check",),
        ("check", "--division", SENSITIVE_MARKER),
        ("check", "--division", "retail", "--config"),
    ],
    ids=[
        "no-command",
        "unknown-option",
        "unknown-command",
        "unexpected-argument",
        "missing-division",
        "unknown-division",
        "missing-config-value",
    ],
)
def test_invalid_usage_returns_two_without_echoing_input(
    arguments: tuple[str, ...],
) -> None:
    result = run_cli(*arguments)

    assert result.returncode == 2
    assert result.stdout == ""
    assert "--help" in result.stderr
    assert SENSITIVE_MARKER not in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize("division", ["data_science", "technology", "retail"])
def test_check_is_deterministic_for_each_division(division: str) -> None:
    first = run_cli("check", "--division", division)
    second = run_cli("check", "--division", division)

    assert (first.returncode, second.returncode) == (0, 0)
    assert (first.stderr, second.stderr) == ("", "")
    assert first.stdout == second.stdout
    assert len(first.stdout.splitlines()) == 1
    assert json.loads(first.stdout) == {
        "division": division,
        "model_ref": "mock",
        "model_version": "1",
        "simulated": True,
        "cost_usd": 0,
        "text": "Resposta simulada. Nenhum modelo de IA foi executado.",
    }


def test_check_accepts_valid_config(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text('provider = "mock"\ntimeout_seconds = 60\n', encoding="utf-8")

    result = run_cli("check", "--division", "retail", "--config", str(path))

    assert result.returncode == 0
    assert json.loads(result.stdout)["division"] == "retail"
    assert result.stderr == ""


@pytest.mark.parametrize("exists", [True, False], ids=["invalid", "missing"])
def test_check_rejects_config_without_leak(tmp_path: Path, exists: bool) -> None:
    path = tmp_path / f"{SENSITIVE_MARKER}.toml"
    if exists:
        path.write_text(f'api_key = "{SENSITIVE_MARKER}"', encoding="utf-8")

    result = run_cli("check", "--division", "retail", "--config", str(path))

    assert result.returncode == 2
    assert result.stdout == ""
    assert "configuração recusada" in result.stderr
    assert SENSITIVE_MARKER not in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize(
    ("handles_error", "expected_code"),
    [(True, 0), (False, 1)],
    ids=["handled", "propagated"],
)
def test_subprocess_network_attempt_is_blocked_and_recorded(
    subprocess_network_log: Path, handles_error: bool, expected_code: int
) -> None:
    script = f"""
import socket, sys
from nexbitlab.adapters.mock import MockAdapter
from nexbitlab.cli import main

class NetworkAdapter(MockAdapter):
    def generate(self, request):
        try:
            with socket.socket() as client:
                client.connect(("127.0.0.1", 9))
        except OSError as error:
            if "rede bloqueada" not in str(error) or not {handles_error}:
                raise
        return super().generate(request)

sys.exit(main(["check", "--division", "retail"], adapter=NetworkAdapter()))
"""
    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, check=False, timeout=30
    )

    assert result.returncode == expected_code
    assert subprocess_network_log.read_text(encoding="utf-8").split() == [
        "guard-active",
        "socket.connect",
    ]
    subprocess_network_log.unlink()
