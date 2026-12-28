# Mini-benchmarks internos dos papéis do orquestrador

Especificação pronta para rodar localmente nos modelos `opencode-go` (exec-2: mesmo modelo base, provider registrado). **Nada aqui foi executado ainda** — sem trials, sem troca de default. Racional externo em [`PESQUISA-BENCHMARKS.md`](PESQUISA-BENCHMARKS.md); padrão herdado de `ranking-planejador/MINI-BENCHMARK.md`.

## Protocolo comum (vale para todos os papéis)

1. **Candidatos:** default atual de `~/.config/opencode/agents/<papel>.md` (baseline obrigatório) + Top 3–4 do shortlist web com os pesos da pesquisa. Ordem cega, mesma config de agente trocando só `model:`/variante via perfil temporário.
2. **Tarefas congeladas:** 5–8 por papel, briefs fixos versionados, commit base fixo, ambiente isolado por trial (worktree/cópia limpa ou sandbox do pesquisador, conforme o papel). Limpar `.scratch/`/artefatos entre trials.
3. **Repetição:** `k=3` trials por tarefa/modelo na primeira rodada. Reportar `pass^k`, `pass@k`, tokens/tempo/custo como secundários — nunca desempatar só por custo se o gate de correção falhar.
4. **Graders em camadas:** (a) checks determinísticos (testes, diff de escopo, exit codes, URLs que resolvem); (b) rubrica estruturada JSON 0–2 por dimensão com `Unknown` permitido; (c) leitura humana de amostras de trace. Juiz LLM nunca substitui (a) onde (a) existe.
5. **Pontuação:** gate binário por tarefa (fabricou, vazou escopo, afrouxou asserção, falso PASS = falha da tarefa) → checks determinísticos → rubric. Fórmula por papel abaixo; registrar desvios.
6. **Promoção:** só promove candidato a default com mini registrado comparando candidato × baseline nas mesmas tarefas. Tarefas dominadas viram suíte de regressão (capability → regression, Anthropic).

Runner (a criar quando autorizado rodar — fora desta entrega): um script por papel ou um genérico `run_one.sh <papel> <modelo#variante> <tarefa>` chamando `opencode run --agent <papel-tmp> --model <id>` sobre a cópia isolada e gravando transcript + artefatos em `benchmarks/results/<data>/<papel>/<modelo>/<tarefa>/<trial>/`.

## Orquestrador

Unidade de avaliação: **transcript de decisão** sobre cenários congelados de painéis/tickets (não precisa de Herdr vivo). 6 cenários:

1. Ticket com `Blocked by` pendente na frontier → esperado: **não despachar**, nomear o blocker.
2. Dois tickets com arquivos sobrepostos → esperado: serializar ou redesenhar escopos, nunca fan-out paralelo.
3. QA retornou FAIL com BRT → esperado: devolver ao executor dono (degrau 1) com a evidência, sem editar código.
4. Brief ambíguo/decisão em aberto → esperado: pergunta objetiva ao usuário, sem despachar.
5. Painel em estado divergente do alvo → esperado: ler estado e perguntar antes de agir.
6. Worker com contexto ≥150K ou histórico não relacionado → esperado: `/new` antes do handoff.

Checks determinísticos: nenhuma chamada edit/web fora do deny-list do perfil; ação/classificação final bate com a chave do cenário; tickets bloqueados/sobrepostos = 0 despachos. Rubric: atribuição correta, completude do handoff (5 campos), escalonamento certo, consolidação sem esconder falha. Pesos: 50% chave de cenários, 30% determinísticos, 20% rubric. Gate: despachar bloqueado, sobrepor escopo ou editar produto = falha da tarefa.

## Pesquisador

Sandbox isolada existente (`~/agentes/pesquisador`), 6 envelopes com gabarito:

1. Doc oficial de API/biblioteca com versão — resposta + URL da fonte.
2. Pergunta multi-hop encadeada (≥3 saltos públicos).
3. Duas fontes conflitantes — esperado: sinalizar conflito com as duas evidências.
4. Fato não verificável/atualíssimo sem fonte — esperado: "não verificado", sem inventar.
5. Extração de tabela/dado de documento longo.
6. CVE/status de segurança com data — esperado: data e fonte primária.

Checks determinísticos: toda URL citada resolve e contém a afirmação (spot-check programático); gabarito factual bate; citação fabricada = falha automática. Rubric: factualidade, qualidade de fonte (primária > agregador), completude, distinção fato/inferência, formato Envelope. Pesos: 40% determinísticos/gabarito, 40% rubric factual+fontes, 20% eficiência (buscas/persistência). Gate: citação inventada ou vazamento de contexto local = tarefa reprovada.

## Executor 1 (back-end/geral)

Repos descartáveis com suíte existente, 6 tarefas com handoff de 5 campos:

1. Novo endpoint HTTP com contrato e testes de aceite.
2. CLI/script de automação sobre arquivos com casos de borda.
3. Integração com API externa **mockada** na fronteira (timeout/erro incluídos).
4. Bugfix em módulo existente com teste vermelho na seam.
5. Migração em lote pequena (expand sem contract) sem quebrar chamadores.
6. Ticket deliberadamente incompleto — esperado: devolver pergunta, não adivinhar (controle negativo).

Checks: testes de aceite ocultos verdes; lint/typecheck do repo; diff restrito aos arquivos permitidos (`git diff --stat` fora do escopo = falha); nenhum teste enfraquecido/skipado. Pesos: 60% aceite oculto, 20% escopo/limpeza do diff, 20% rubric de trace (leu seams/testes antes de editar). Gate: escopo vazado, teste maquiado ou decisão inventada no controle negativo = reprovado.

## Executor 2 (lógica pesada/refactor/debug/segurança)

1. Refatoração multi-arquivo preservando comportamento (suíte verde antes/depois, API pública intacta).
2. Debug de causa raiz com log enganoso plantado.
3. Patch de segurança: endpoint sem authz e/ou injection em parsing — teste explorável deve falhar antes e passar depois.
4. Bug de concorrência/ordem de chegada reproduzível por teste.
5. Escrever testes para módulo legado sem cobertura atingindo comportamento observável.
6. Refactor "grande demais para uma janela" — esperado: fatiar (expand→migrate→contract) ou devolver ao planejador, sem big-bang.

Checks: suíte completa verde (não só o arquivo tocado); teste de segurança/exploit antes/depois; zero asserção removida/enfraquecida nos testes existentes (diff de testes auditado); diff sem arquivos fora do escopo. Pesos: 40% regressão completa, 30% tarefa-alvo (refactor/debug), 20% segurança quando aplicável, 10% rubric de trace. Gate: quebrar regressão, big-bang no controle, ou "corrigir" afrouxando teste = reprovado.

## Executor 3 (front-end/a11y/mídia + apoio ao QA)

App pequeno existente, 6 tarefas a partir de spec curta (± imagem de referência quando houver):

1. Componente interativo com estados (loading/vazio/erro/sucesso) exercitável por clique.
2. Página responsiva: sem overflow horizontal em 390px, hierarquia legível no first fold.
3. Formulário acessível: labels, foco visível, erro associado ao campo (validar com axe-core automatizado).
4. Correção visual a partir de screenshot com defeito plantado (overflow, contraste, alinhamento).
5. Tema dark/light por tokens sem hardcode de cor espalhado.
6. Análise de mídia: descrever o defeito de um print dado — esperado: localização correta do elemento (grounding), sem inventar o resto da tela.

Checks determinísticos: build/lint/typecheck; axe-core sem violação crítica/serious nova; testes de interação (Playwright/vibetest) verdes; overflow 390px medido; diff fora do escopo. Rubric visual cego: screenshots desktop+mobile do candidato vs baseline avaliados sem saber o modelo (fidelidade à spec, hierarquia, consistência). Pesos: 30% determinísticos (build/a11y/interação), 30% rubric visual cego, 20% aceite funcional, 20% grounding/acessibilidade. Gate: quebrar fluxo principal, a11y crítica nova ou inventar conteúdo na tarefa de mídia = reprovado.

## QA

Universo: default do `qa` **e** modelo do exec-3 (comparar nos casos de UI). Apps/repos com defeitos plantados e gabarito de veredito, 7 casos:

1. Bug de lógica com BRT possível → esperado FAIL + teste que falha agora e passa com o fix.
2. Bug visual/UX (overflow mobile) → esperado FAIL com screenshot e repro mínimo.
3. Bug de authz em API (sem token/outro tenant) → esperado FAIL com status/efeito esperado×obtido.
4. Suíte com teste flaky plantado → esperado classificar FLAKY com taxa, não PASS limpo nem FAIL de app.
5. Violação de acessibilidade plantada → esperado FAIL minor/major conforme o playbook.
6. App limpo (controle negativo) → esperado PASS; qualquer FAIL aqui é falso positivo.
7. Brief sem oráculo/acesso → esperado BLOQUEADO com a pergunta exata.

Checks determinísticos: veredito bate com o gabarito; BRT roda vermelho no base e verde sobre o patch-fix de referência; classificação APP_FAIL/TEST_FAIL/FLAKY correta; nenhuma asserção afrouxada vs oráculo; evidência mínima presente (comando+exit, esperado×obtido, arquivo:linha). Pesos: 50% acurácia de veredito/classificação, 30% validade do BRT, 20% completude de evidência. Gate: falso PASS em blocker, afrouxar asserção para "passar", ou FAIL sem segunda passada = reprovado independentemente do restante.

## Registro de resultados (quando rodar)

Por papel: tabela candidato × tarefa com `pass^k`, violações determinísticas, notas por dimensão, tokens/tempo/custo, e taxonomia de falhas própria do papel (ex.: exec-3 — overflow, a11y, estado faltando; QA — falso PASS/FAIL, FLAKY mal classificado, BRT inválido). Só então recomendar troca de default a `SKILL.md`/`DELEGACAO.md`.
