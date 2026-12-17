# Nexbit Labs — Discovery Engine

> Descobrindo o que ainda não sabemos.

Laboratório computacional de descoberta de conhecimento com IA, experimentação reproduzível e equipes multidisciplinares adaptativas. As três linhas iniciais são Ciência de Dados, Tecnologia e Varejo.

## Estado
As Sprints 00 e 01 foram aprovadas. A versão 0.1.0 entrega a base Python descrita no [roadmap](docs/ROADMAP.md).

O que existe hoje é um pacote local com uma linha de comando. Ela verifica a configuração, as três divisões e o contrato com modelos usando um simulador. Nenhum agente operacional, modelo de IA real, experimento ou resultado científico foi implementado ou produzido.

## Instalação

Requer Python 3.12 e acesso ao PyPI para baixar as dependências. Não requer credenciais.

Execute os comandos no diretório deste README, em `nexbitlab/` a partir da raiz Git. O Git ignora o ambiente virtual, os arquivos de compilação e o `config.toml` local.

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install --require-hashes -r requirements-dev.lock
.\.venv\Scripts\python -m pip install --no-deps .
.\.venv\Scripts\nexbitlab --version
```

Se o Python 3.12 for gerenciado pelo uv, substitua a primeira linha por `uv venv --seed --python 3.12 .venv`.

### Linux e macOS

A sequência é equivalente, mas ainda não foi verificada nesses sistemas.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements-dev.lock
.venv/bin/python -m pip install --no-deps .
.venv/bin/nexbitlab --version
```

## Uso

Os exemplos usam o caminho do Windows e não exigem ativar o ambiente virtual. No Linux e no macOS, troque `.\.venv\Scripts\` por `.venv/bin/`.

```powershell
.\.venv\Scripts\nexbitlab --help
.\.venv\Scripts\nexbitlab check --division data_science
.\.venv\Scripts\nexbitlab check --division technology
.\.venv\Scripts\nexbitlab check --division retail
```

| Divisão | Identificador |
|---|---|
| Ciência de Dados | `data_science` |
| Tecnologia | `technology` |
| Varejo | `retail` |

Em caso de sucesso, `check` emite uma linha JSON:

```json
{"division": "retail", "model_ref": "mock", "model_version": "1", "simulated": true, "cost_usd": 0.0, "text": "Resposta simulada. Nenhum modelo de IA foi executado."}
```

| Código de saída | Significado |
|---|---|
| 0 | Sucesso |
| 1 | Falha interna ou resposta inválida do adaptador de modelo |
| 2 | Uso inválido ou configuração recusada |

Em caso de erro, a saída padrão fica vazia. A mensagem vai para a saída de erro e não reproduz os valores recebidos.

### Simulador e seus limites

O `check` usa um adaptador simulado que devolve sempre o mesmo texto, nas três divisões. Ele não acessa a rede, não lê dados, não consulta fontes e não tem custo. Os campos `simulated` e `cost_usd` deixam isso explícito.

Um resultado com código 0 mostra apenas que a instalação, a configuração e os contratos internos funcionam. Ele não mede qualidade de raciocínio, não avalia nenhum modelo de IA e não constitui pesquisa ou evidência científica.

### Configuração opcional

Sem `--config`, valem os padrões. O arquivo TOML aceita somente estes campos:

| Campo | Valores aceitos | Padrão |
|---|---|---|
| `provider` | `"mock"` | `"mock"` |
| `timeout_seconds` | Inteiro de 1 a 60 | `10` |

**`timeout_seconds` ainda não controla a duração da execução.** O valor é validado, mas não interrompe nada nesta etapa.

O arquivo deve estar em UTF-8 sem BOM, uma marca invisível que alguns programas gravam no início do arquivo. Com BOM, a configuração é recusada com código 2. No VS Code, escolha a codificação “UTF-8”, e não “UTF-8 with BOM”. No Windows PowerShell 5.1, `-Encoding utf8` grava BOM. Como esses campos só usam caracteres ASCII, use `-Encoding ascii`:

```powershell
Set-Content -Encoding ascii config.toml 'provider = "mock"', 'timeout_seconds = 10'
.\.venv\Scripts\nexbitlab check --division retail --config config.toml
```

## Documentação
- [Manifesto](docs/MANIFESTO.md)
- [Método científico](docs/SCIENTIFIC_METHOD.md)
- [Arquitetura](docs/ARCHITECTURE.md)
- [Agentes adaptativos](docs/AGENT_SYSTEM.md)
- [Governança](docs/GOVERNANCE.md)
- [Roadmap](docs/ROADMAP.md)
- [Pesquisa inicial](docs/RESEARCH_001.md)
- [Modelo comercial](docs/BUSINESS.md)

## Desenvolvimento
Python, ambiente local no VS Code, GitHub, Codex para planejamento/revisão e Claude Code para implementação. Ver [AGENTS.md](AGENTS.md).

Verificações locais, no mesmo ambiente da instalação:

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\ruff check .
.\.venv\Scripts\ruff format --check .
.\.venv\Scripts\mypy src
```

Os testes examinam o pacote instalado. Depois de alterar o código, reinstale o pacote com `.\.venv\Scripts\python -m pip install --no-deps .` no Windows ou `.venv/bin/python -m pip install --no-deps .` no Linux e no macOS.

O [fluxo de integração contínua](../.github/workflows/ci.yml) está configurado para verificar pull requests e pushes em `main`. Também permite acionamento manual. Em Ubuntu com Python 3.12, instala o pacote, executa `pip check` e repete as verificações acima. Cada nova execução substitui a anterior ainda em andamento para o mesmo evento e referência.

Não incluir dados de clientes, dados pessoais, credenciais ou pesquisas confidenciais neste repositório público. A disponibilidade pública do código não implica licença de uso; a estratégia de licenciamento ainda será definida pelo titular.
