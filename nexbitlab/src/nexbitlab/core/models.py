"""Contratos de entrada e saída de modelos, independentes de fornecedor."""

from enum import StrEnum
from typing import Annotated, Protocol

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

# Exige ao menos um caractere visível, sem alterar o texto recebido.
NonBlankText = Annotated[str, StringConstraints(pattern=r"\S")]


class Division(StrEnum):
    """Divisões de pesquisa aceitas."""

    DATA_SCIENCE = "data_science"
    TECHNOLOGY = "technology"
    RETAIL = "retail"


class ContractModel(BaseModel):
    """Base imutável e estrita, cujas mensagens de erro omitem os valores recebidos."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        hide_input_in_errors=True,
        # Sem isto, instâncias criadas com model_construct escapariam da validação.
        revalidate_instances="always",
        strict=True,
    )


class ModelRequest(ContractModel):
    """Entrada enviada a um adaptador."""

    # Aceita também o identificador textual, forma recebida nas fronteiras.
    division: Annotated[Division, Field(strict=False)]
    prompt: Annotated[NonBlankText, Field(repr=False)]


class ModelResponse(ContractModel):
    """Saída de um adaptador, com origem, simulação e custo sempre explícitos."""

    model_ref: NonBlankText
    model_version: NonBlankText
    simulated: bool
    cost_usd: Annotated[float, Field(ge=0, allow_inf_nan=False)]
    text: NonBlankText


class ModelAdapter(Protocol):
    """Interface comum aos adaptadores de modelo."""

    def generate(self, request: ModelRequest) -> ModelResponse:
        """Produz uma resposta para a entrada validada."""
        ...


class ModelAdapterError(RuntimeError):
    """Falha do adaptador, descrita sem detalhes da entrada ou da causa original."""


def generate_response(adapter: ModelAdapter, request: ModelRequest) -> ModelResponse:
    """Valida a entrada, chama o adaptador e valida a resposta.

    Entrada inválida gera ValidationError sem chamar o adaptador. Exceção ou
    resposta inválida do adaptador gera ModelAdapterError.
    """
    valid_request = ModelRequest.model_validate(request)

    # Captura ampla intencional: um adaptador pode lançar qualquer exceção.
    # "from None" mantém a causa original fora do rastreamento de pilha impresso.
    try:
        response: object = adapter.generate(valid_request)
    except Exception:  # noqa: BLE001
        raise ModelAdapterError("falha na execução do adaptador de modelo") from None

    if not isinstance(response, ModelResponse):
        raise ModelAdapterError("resposta inválida do adaptador de modelo")
    try:
        return ModelResponse.model_validate(response)
    except ValidationError:
        raise ModelAdapterError("resposta inválida do adaptador de modelo") from None
