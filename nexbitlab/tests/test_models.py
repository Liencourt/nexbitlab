"""Testes dos contratos de modelo e das falhas de adaptador (A4)."""

import traceback
from typing import Any

import pytest
from pydantic import ValidationError

from nexbitlab.core.models import (
    Division,
    ModelAdapterError,
    ModelRequest,
    ModelResponse,
    generate_response,
)

SENSITIVE_MARKER = "SYNTHETIC-SECRET-MARKER"
VALID_RESPONSE: dict[str, Any] = {
    "model_ref": "synthetic-model",
    "model_version": "test",
    "simulated": True,
    "cost_usd": 0.0,
    "text": "synthetic text",
}


class StubAdapter:
    """Registra as entradas e devolve ou lança o resultado configurado."""

    def __init__(self, outcome: Any) -> None:
        self.outcome = outcome
        self.requests: list[ModelRequest] = []

    def generate(self, request: ModelRequest) -> ModelResponse:
        self.requests.append(request)
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        return self.outcome  # type: ignore[no-any-return]


def make_request() -> ModelRequest:
    return ModelRequest(division=Division.TECHNOLOGY, prompt=SENSITIVE_MARKER)


def test_divisions_are_exactly_the_three_supported() -> None:
    assert [division.value for division in Division] == [
        "data_science",
        "technology",
        "retail",
    ]


@pytest.mark.parametrize("division", ["data_science", "technology", "retail"])
def test_request_accepts_each_division_identifier(division: str) -> None:
    request = ModelRequest.model_validate({"division": division, "prompt": " a "})

    assert request.division is Division(division)
    assert request.prompt == " a "


@pytest.mark.parametrize(
    "values",
    [
        {"division": "retail", "prompt": ""},
        {"division": "retail", "prompt": " \t\n"},
        {"division": "retail", "prompt": 1},
        {"division": "retail"},
        {"division": SENSITIVE_MARKER, "prompt": "a"},
        {"division": "RETAIL", "prompt": "a"},
        {"division": None, "prompt": "a"},
        {"prompt": "a"},
        {"division": "retail", "prompt": "a", "extra": SENSITIVE_MARKER},
    ],
)
def test_invalid_request_is_rejected_without_leak(values: dict[str, Any]) -> None:
    with pytest.raises(ValidationError) as caught:
        ModelRequest.model_validate(values)

    assert SENSITIVE_MARKER not in str(caught.value)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("model_ref", ""),
        ("model_version", " "),
        ("model_version", 1),
        ("simulated", "true"),
        ("simulated", 1),
        ("cost_usd", -0.01),
        ("cost_usd", "0"),
        ("cost_usd", False),
        ("cost_usd", float("nan")),
        ("cost_usd", float("inf")),
        ("text", ""),
        ("text", None),
        ("extra", "a"),
    ],
)
def test_invalid_response_is_rejected(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        ModelResponse.model_validate({**VALID_RESPONSE, field: value})


@pytest.mark.parametrize("field", sorted(VALID_RESPONSE))
def test_response_requires_every_field(field: str) -> None:
    values = {name: value for name, value in VALID_RESPONSE.items() if name != field}

    with pytest.raises(ValidationError):
        ModelResponse.model_validate(values)


def test_contracts_are_immutable() -> None:
    request = make_request()
    response = ModelResponse(**VALID_RESPONSE)

    with pytest.raises(ValidationError):
        request.prompt = "b"
    with pytest.raises(ValidationError):
        response.cost_usd = 1.0


def test_request_representation_omits_prompt() -> None:
    assert SENSITIVE_MARKER not in repr(make_request())
    assert SENSITIVE_MARKER not in str(make_request())


def test_valid_response_is_returned_after_single_call() -> None:
    expected = ModelResponse(**VALID_RESPONSE)
    adapter = StubAdapter(expected)
    request = make_request()

    assert generate_response(adapter, request) == expected
    assert adapter.requests == [request]


@pytest.mark.parametrize(
    "request_values",
    [{"division": Division.RETAIL, "prompt": ""}, {"division": "unknown"}, {}],
    ids=["empty-prompt", "unknown-division", "missing-fields"],
)
def test_invalid_request_never_reaches_adapter(request_values: dict[str, Any]) -> None:
    adapter = StubAdapter(ModelResponse(**VALID_RESPONSE))
    bypassed_request = ModelRequest.model_construct(**request_values)

    with pytest.raises(ValidationError):
        generate_response(adapter, bypassed_request)

    assert adapter.requests == []


@pytest.mark.parametrize(
    "outcome",
    [
        RuntimeError(SENSITIVE_MARKER),
        OSError(SENSITIVE_MARKER),
        None,
        SENSITIVE_MARKER,
        VALID_RESPONSE,
        ModelResponse.model_construct(text=SENSITIVE_MARKER),
        ModelResponse.model_construct(**{**VALID_RESPONSE, "cost_usd": -1.0}),
        ModelResponse.model_construct(**{**VALID_RESPONSE, "simulated": "yes"}),
    ],
    ids=[
        "exception",
        "os-error",
        "none",
        "text",
        "mapping",
        "missing-fields",
        "negative-cost",
        "invalid-simulated",
    ],
)
def test_adapter_failure_is_sanitized(outcome: object) -> None:
    with pytest.raises(ModelAdapterError) as caught:
        generate_response(StubAdapter(outcome), make_request())

    printed = "".join(traceback.format_exception(caught.value))
    assert SENSITIVE_MARKER not in printed


def test_interruption_is_not_hidden() -> None:
    with pytest.raises(KeyboardInterrupt):
        generate_response(StubAdapter(KeyboardInterrupt()), make_request())
