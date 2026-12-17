"""Bloqueio de rede aplicado a todos os testes, neste processo e em subprocessos."""

import os
import socket
from collections.abc import Iterator
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def network_attempts(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[str]]:
    """Recusa conexões e reprova o teste que tentar alguma, mesmo se tratar o erro."""
    attempts: list[str] = []

    def block(target: object, name: str) -> None:
        def refuse(*args: object, **kwargs: object) -> None:
            attempts.append(name)
            raise OSError("rede bloqueada nos testes")

        monkeypatch.setattr(target, name, refuse)

    for method in ("connect", "connect_ex", "sendto"):
        block(socket.socket, method)
    for function in ("getaddrinfo", "gethostbyname"):
        block(socket, function)

    yield attempts

    assert attempts == [], "o teste tentou acessar a rede"


@pytest.fixture(autouse=True)
def subprocess_network_log(
    monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> Iterator[Path]:
    """Estende o bloqueio aos subprocessos Python, que herdam estas variáveis."""
    log = tmp_path_factory.mktemp("network") / "attempts.log"
    guard_directory = str(Path(__file__).parent / "subprocess_guard")
    monkeypatch.setenv("NEXBITLAB_TEST_NETWORK_LOG", str(log))
    monkeypatch.setenv("PYTHONPATH", guard_directory, prepend=os.pathsep)

    yield log

    entries = log.read_text(encoding="utf-8").split() if log.exists() else []
    attempts = [entry for entry in entries if entry != "guard-active"]
    assert attempts == [], "um subprocesso do teste tentou acessar a rede"
