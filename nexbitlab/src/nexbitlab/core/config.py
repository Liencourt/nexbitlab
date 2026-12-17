"""Configuração local validada, lida de um arquivo TOML opcional."""

import tomllib
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, ValidationError

from nexbitlab.core.models import ContractModel


class AppConfig(ContractModel):
    """Configuração aceita nesta etapa, restrita ao provedor simulado."""

    provider: Literal["mock"] = "mock"
    timeout_seconds: Annotated[int, Field(ge=1, le=60)] = 10


class ConfigError(ValueError):
    """Configuração recusada, descrita sem reproduzir caminho ou conteúdo."""


def load_config(path: Path | None = None) -> AppConfig:
    """Devolve os padrões ou a configuração validada do arquivo indicado."""
    if path is None:
        return AppConfig()

    # "from None" mantém o conteúdo do arquivo fora do rastreamento de pilha impresso.
    try:
        with path.open("rb") as file:
            values = tomllib.load(file)
    except OSError:
        raise ConfigError("arquivo de configuração ausente ou ilegível") from None
    except (ValueError, RecursionError):
        raise ConfigError("arquivo de configuração não é um TOML válido") from None

    try:
        return AppConfig.model_validate(values)
    except ValidationError:
        raise ConfigError(
            'configuração inválida: use somente provider = "mock" '
            "e timeout_seconds inteiro de 1 a 60"
        ) from None
