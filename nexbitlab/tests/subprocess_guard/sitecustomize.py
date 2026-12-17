"""Bloqueio de rede em subprocessos de teste, carregado pelo Python ao iniciar.

O conftest inclui este diretório em PYTHONPATH e indica o arquivo de registro.
"""

import os
import sys

LOG_PATH = os.environ.get("NEXBITLAB_TEST_NETWORK_LOG")
NETWORK_EVENTS = {
    "socket.bind",
    "socket.connect",
    "socket.getaddrinfo",
    "socket.gethostbyaddr",
    "socket.gethostbyname",
    "socket.getnameinfo",
    "socket.sendmsg",
    "socket.sendto",
}


def record(path: str, entry: str) -> None:
    with open(path, "a", encoding="utf-8") as log:
        log.write(f"{entry}\n")


def install(path: str) -> None:
    def refuse_network(event: str, _: tuple[object, ...]) -> None:
        if event in NETWORK_EVENTS:
            record(path, event)
            raise OSError("rede bloqueada nos testes")

    sys.addaudithook(refuse_network)
    record(path, "guard-active")


if LOG_PATH:
    install(LOG_PATH)
