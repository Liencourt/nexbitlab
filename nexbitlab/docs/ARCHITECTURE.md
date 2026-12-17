# Arquitetura técnica — proposta inicial

Fluxo: solicitação -> Research Director -> análise de competências -> equipe -> revisão de fontes -> hipóteses -> protocolo -> experimentação -> avaliação independente -> revisão humana -> registro de conhecimento.

## Componentes
- API/CLI de pesquisas: entrada estruturada e acompanhamento de estado.
- Orquestrador: máquina de estados persistente, tarefas idempotentes, retries limitados, cancelamento e budgets.
- Adaptadores de LLM: interface independente de fornecedor, outputs estruturados, registro de modelo/versão/custo; mock para testes sem API.
- Agent Architect, Factory, Registry, Evaluator, Team Builder e Tool Registry: composição adaptativa e autorização.
- Knowledge: catálogo de fontes, proveniência, recuperação de trechos e controle de acesso.
- Experiment runner: execução isolada, sem rede por padrão, limites de CPU/RAM/tempo, artefatos imutáveis.
- Validation: baselines, testes estatísticos e revisão independente.
- Audit: eventos, decisões, versões, custos, evidências e aprovações.

## Dados e infraestrutura
Começar com Python, Pydantic, CLI, SQLite local e arquivos de artefatos. Docker para execução isolada antes de código gerado por agentes. PostgreSQL para operação multiusuário; GCP, armazenamento de objetos, busca vetorial e grafo apenas quando houver necessidade demonstrada. Interfaces desacopladas permitem migração. Não fixar frameworks de agentes antes de uma avaliação técnica.

## Entidades
ResearchProject, ResearchRun, AgentSpec, AgentVersion, Qualification, Team, Task, Source, Hypothesis, Protocol, Experiment, Evidence, Review, Approval, AuditEvent, Budget. IDs estáveis e referências a versões.

## Estrutura futura
src/nexbitlab/{core,orchestrator,agents,knowledge,experimentation,validation,governance}; tests/; labs/{data_science,technology,retail}; notebooks/; infrastructure/.

Decisões de tecnologia são propostas reversíveis; documentar ADRs. MVP não exige interface web, Kubernetes, grafo ou múltiplos fornecedores reais.
