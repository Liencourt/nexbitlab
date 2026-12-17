# Sistema de agentes adaptativos

## Permanentes
Research Director: objetivos, planejamento, coordenação e lacunas de competência.
Researcher: fontes e revisão de literatura.
Hypothesis Generator: hipóteses falsificáveis.
Experiment Engineer: protocolos e código experimental.
Scientific Reviewer: crítica, estatística e avaliação independente.
Knowledge Curator: evidências, metadados e resultados.
Agent Architect: especifica especialistas necessários, prioriza reutilização e solicita criação.

## Módulos de software
Agent Factory instancia especificações declarativas sem gerar código executável arbitrário. Registry mantém versões, capacidades, status e resultados de qualificação. Evaluator aplica testes independentes com respostas conhecidas. Team Builder seleciona competências aprovadas. Tool Registry controla ferramentas. Governança é imposta por código, não por prompts.

## Contrato AgentSpec
id, version, role, domain, capabilities, limitations, model_ref, instruction_version, source_refs, allowed_tools, data_scope, budget, max_delegation_depth, qualification_suite, owner, status.

## Ciclo
Necessidade -> busca de especialista existente -> especificação -> fontes e ferramentas autorizadas -> qualificação -> aprovação -> execução -> avaliação -> reutilização/suspensão. Falha de qualificação implica bloqueio ou revisão humana. Agentes não podem aprovar a si mesmos nem ampliar permissões.

Exemplo: uma pesquisa de perfuração pode solicitar geólogo e geofísico; o Architect define competências e a Factory instancia configurações, mas a aprovação exige avaliação e, para decisões de engenharia reais, especialista humano qualificado. Não equivale a formação profissional nem treinamento de novos pesos do modelo.

## Limites iniciais propostos
Até 3 especialistas dinâmicos por pesquisa, delegação de profundidade 1, criação mediada pelo orquestrador, orçamento e prazo explícitos, parada em erro ou limite. Configuráveis apenas por operador autorizado. Sem autoalteração de políticas ou implantação autônoma de código.

## Teste de aceite
Dado um problema que exige habilidade ausente, o sistema detecta a lacuna, cria uma especificação, executa uma suíte de qualificação, bloqueia agente reprovado e permite reutilizar versão aprovada. Auditar todas as etapas. Usar fixtures sintéticas no primeiro teste.
