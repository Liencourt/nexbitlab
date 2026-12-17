"""Interface de linha de comando do Discovery Engine."""

import argparse
import json
import sys
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path
from typing import NoReturn

from nexbitlab.adapters.mock import MockAdapter
from nexbitlab.core.config import ConfigError, load_config
from nexbitlab.core.models import (
    Division,
    ModelAdapter,
    ModelRequest,
    generate_response,
)

PROGRAM_NAME = "nexbitlab"
EXIT_SUCCESS = 0
EXIT_INTERNAL_ERROR = 1
EXIT_USAGE_ERROR = 2
SYNTHETIC_PROMPT = "Entrada sintética de verificação, sem pergunta de pesquisa."


class SanitizedArgumentParser(argparse.ArgumentParser):
    """Analisador que informa uso inválido sem repetir os valores recebidos."""

    def error(self, message: str) -> NoReturn:
        # A mensagem do argparse reproduz os argumentos digitados, por isso é descartada.
        self.exit(
            EXIT_USAGE_ERROR,
            f"{PROGRAM_NAME}: uso inválido. Consulte '{PROGRAM_NAME} --help'.\n",
        )


def build_parser() -> argparse.ArgumentParser:
    """Monta o analisador de argumentos da CLI."""
    parser = SanitizedArgumentParser(
        prog=PROGRAM_NAME,
        description="Nexbit Labs — Discovery Engine",
        add_help=False,
        allow_abbrev=False,
    )
    options = parser.add_argument_group("opções")
    options.add_argument(
        "-h", "--help", action="help", help="mostra esta ajuda e encerra"
    )
    options.add_argument(
        "--version",
        action="version",
        version=f"{PROGRAM_NAME} {version(PROGRAM_NAME)}",
        help="mostra a versão instalada e encerra",
    )

    commands = parser.add_subparsers(
        title="comandos", dest="command", metavar="<comando>", required=True
    )
    check_summary = "verifica uma divisão com modelo simulado e emite uma linha JSON"
    check = commands.add_parser(
        "check",
        help=check_summary,
        description=check_summary,
        add_help=False,
        allow_abbrev=False,
    )
    check_options = check.add_argument_group("opções")
    check_options.add_argument(
        "-h", "--help", action="help", help="mostra esta ajuda e encerra"
    )
    check_options.add_argument(
        "--division",
        choices=[division.value for division in Division],
        required=True,
        help="divisão de pesquisa",
    )
    check_options.add_argument(
        "--config",
        type=Path,
        metavar="<arquivo>",
        help="configuração TOML opcional, em UTF-8 sem BOM",
    )
    return parser


def run_check(
    division: Division, config_path: Path | None, adapter: ModelAdapter
) -> int:
    """Verifica uma divisão, com JSON em stdout ou mensagem fixa em stderr."""
    # Captura ampla intencional: nenhuma falha pode expor detalhes nem, no caso de
    # SystemExit lançado por um adaptador, definir o código de saída do processo.
    try:
        load_config(config_path)
        request = ModelRequest(division=division, prompt=SYNTHETIC_PROMPT)
        response = generate_response(adapter, request)
        # json.dumps emite só ASCII, válido em qualquer codificação de saída.
        print(json.dumps({"division": division.value, **response.model_dump()}))
    except ConfigError:
        print(
            f"{PROGRAM_NAME}: configuração recusada. Use um arquivo TOML em UTF-8 "
            'sem BOM, somente com provider = "mock" e timeout_seconds inteiro '
            "de 1 a 60.",
            file=sys.stderr,
        )
        return EXIT_USAGE_ERROR
    except (Exception, SystemExit):  # noqa: BLE001
        print(f"{PROGRAM_NAME}: falha interna na verificação.", file=sys.stderr)
        return EXIT_INTERNAL_ERROR
    return EXIT_SUCCESS


def main(argv: Sequence[str] | None = None, adapter: ModelAdapter | None = None) -> int:
    """Executa a CLI e devolve o código de saída do processo.

    O adaptador pode ser injetado. Sem indicação, usa o simulado.
    """
    arguments = build_parser().parse_args(argv)
    return run_check(
        Division(arguments.division),
        arguments.config,
        MockAdapter() if adapter is None else adapter,
    )
