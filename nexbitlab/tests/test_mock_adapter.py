"""Testes do adaptador simulado e do bloqueio de rede (A4)."""

import socket

import pytest

from nexbitlab.adapters.mock import MockAdapter
from nexbitlab.core.models import Division, ModelRequest, generate_response

PROMPT_MARKER = "SYNTHETIC-PROMPT-MARKER"


@pytest.mark.parametrize("division", list(Division))
def test_mock_is_deterministic_free_and_labelled(division: Division) -> None:
    request = ModelRequest(division=division, prompt=PROMPT_MARKER)

    first = generate_response(MockAdapter(), request)
    second = generate_response(MockAdapter(), request)

    assert first.model_dump_json() == second.model_dump_json()
    assert first.simulated is True
    assert first.cost_usd == 0
    assert PROMPT_MARKER not in first.model_dump_json()


def test_mock_response_is_fixed_for_its_version() -> None:
    request = ModelRequest(division=Division.RETAIL, prompt=PROMPT_MARKER)

    # Mudança em qualquer campo exige nova model_version e atualização deste teste.
    assert MockAdapter().generate(request).model_dump() == {
        "model_ref": "mock",
        "model_version": "1",
        "simulated": True,
        "cost_usd": 0.0,
        "text": "Resposta simulada. Nenhum modelo de IA foi executado.",
    }


def test_network_is_blocked_and_recorded(network_attempts: list[str]) -> None:
    with pytest.raises(OSError, match="rede bloqueada"):
        socket.create_connection(("127.0.0.1", 9), timeout=1)
    with socket.socket() as client, pytest.raises(OSError, match="rede bloqueada"):
        client.connect(("127.0.0.1", 9))

    assert network_attempts == ["getaddrinfo", "connect"]
    network_attempts.clear()
