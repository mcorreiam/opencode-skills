# Seleção de modelos do orquestrador — benchmarks web por papel (pesquisa)

Data: 2026-12-24
Escopo: quais benchmarks **externos** usar para selecionar modelos dos papéis `orquestrador`, `pesquisador`, `exec-1`, `exec-2`, `exec-3` e `qa` da skill `orquestrador` — no mesmo espírito de `ranking-planejador` (shortlist por evidência externa, desempate no mini-benchmark interno). Seleção executada em 2026-12-24 sobre estes pesos: [`results/SELECAO-2026-12-24.md`](results/SELECAO-2026-12-24.md) (+ JSON). **Nenhum mini-benchmark foi executado e nenhum default foi alterado.** Os mini-benchmarks locais estão especificados em [`MINI-BENCHMARK.md`](MINI-BENCHMARK.md).

Defaults atuais (referência, não são recomendação): orquestrador `opencode-go/muse-ember-1.1#high`; pesquisador `opencode-go/minimax-m3.1-flash#high`; exec-1 `opencode-go/deepseek-v4.1-flash#high`; exec-2 `openrouter/deepseek/deepseek-v4.1-flash-1214#high` (exceção histórica fora do `opencode-go`); exec-3 `opencode-go/qwen3.8-flash#medium`; qa `opencode-go/deepseek-v4.1-flash#high`.

## Princípios (herdados da pesquisa do planejador)

- **Outcome a jusante manda**: o sinal mais forte é o resultado observável (teste verde, resposta com fonte verificável, delegação correta), não a prosa. Anthropic, *Demystifying evals for AI agents*; OpenAI, *Testing Agent Skills Systematically with Evals*.
- **Checks determinísticos antes de juiz LLM**; rubrica estruturada com `Unknown`, calibração humana pequena e leitura de traces (Anthropic; OpenAI; Microsoft, *Measuring Quality with LLM Judges*).
- **Capability vs regressão** (Anthropic): tarefas difíceis selecionam candidatos; tarefas dominadas viram suíte de regressão para futuras trocas de default. Reportar `pass^k` (consistência), não só `pass@k`.
- **Mesmas regras do `ranking-planejador`**: universo `opencode-go` (exec-2: comparar o mesmo modelo base onde existir; diferença de provider vira coluna de custo/latência, não score), coleta sempre ao vivo com `as_of`, `n/d` explícito em vez de precisão falsa, penalidade por dado ausente (10% por componente ponderado ausente, 15% por gate `sem_dado`), Top 3 exige cobertura alta, contexto/preço como desempate. Os pesos abaixo são **v1 propostos** para calibrar na primeira coleta por papel.

## Disponibilidade no Artificial Analysis (verificado por sonda em 2026-12-24)

Endpoints públicos `https://artificialanalysis.ai/api/evaluations/<slug>/models` com HTTP 200: `tau2-bench`, `automationbench-aa`, `livecodebench`, `hle-diamond`, `gpqa-diamond`, `ifbench`, `omniscience`, e os já usados pelo planejador (`frontiercode-2-0`, `terminalbench-4-1`, `artificial-analysis-long-context-reasoning`, `aa-briefcase`, `gdpval-aa`). **Sem endpoint AA** (404): `browsecomp`, `gaia`, `simpleqa`, `swe-bench-verified`, `swe-bench-pro`, `bfcl`, arenas de front-end. Consequência: pesquisador e exec-3/QA **não** podem ser selecionados só com endpoints AA — a coleta nesses papéis combina AA (gates) + leaderboard externo snapshotado com data, e o mini-benchmark interno pesa mais.

## Matriz por papel

### Orquestrador (coordenador)

Trabalho real: despachar com handoff de 5 campos, respeitar frontier/blocker e escopos disjuntos, cobrar aceite, consolidar sem esconder falha, escalar na escada certa e **não** editar código nem navegar na web. Modos de falha: inventar decisão, despachar bloqueado, sobrepor escopo, ignorar FAIL/`blocked`, consolidar verboso escondendo o essencial.

| Benchmark | Peso v1 | Por quê (proxy) | Fonte |
|---|---:|---|---|
| τ²-Bench | 25 | Conversa multi-turn em controle dual com política explícita e estado final verificado; mede seguir regra sob pressão do interlocutor e consistência via `pass^k` | arXiv:2506.07982; `tau2-bench` no AA |
| AutomationBench-AA | 20 | Workflow cross-app com estado final conferido em vários sistemas; proxy de fan-out/fan-in (vários painéis, um estado consolidado) | arXiv:2604.18934; Zapier AutomationBench; AA |
| BFCL V4 (multi-turn) | 20 | Aderência de chamada de função: selecionar ferramenta certa, não inventar chamada/argumento — o coordenador só fala com Herdr/prompts | Berkeley gorilla leaderboard |
| IFBench | 15 | Seguir restrições de formato/proibição (equivalente às negações do perfil e ao template de handoff) | AA |
| GDPval-AA | 10 | Entregável profissional longo e legível; proxy fraco da consolidação ao usuário | AA |
| AA-LCR | 10 | Rastrear contexto longo de sessão/handoffs antes de decidir | AA |

Gates: hallucination (AA-Omniscience) igual ao planejador; IFBench < 50 elimina. Contexto ≥ 200k. **Custo/latência pesam como desempate forte** (roda em toda interação, não 1x por feature). Limites: τ²/AutomationBench são domínio de atendimento/SaaS — medem confiabilidade de política+ferramenta, **não** coordenação Herdr; benchmarks de orquestração multi-agente dedicada (WorkflowArena, OrchBench, MS-Eval) existem mas são imaturos/pequenos — acompanhar, não usar como fonte primária ainda.

### Pesquisador

Trabalho real: responder Envelope Fechado com web atual, fontes verificáveis, incerteza explícita e zero vazamento de contexto do repo. Falha grave: citação inventada, resposta confiante sem fonte, perder-se em navegação.

| Benchmark | Peso v1 | Por quê | Fonte |
|---|---:|---|---|
| BrowseComp | 30 | Perguntas multi-hop difíceis que exigem persistência de navegação; sucessor direto do SimpleQA para agentes de busca | OpenAI, arXiv:2504.12516 |
| DeepResearch Bench (RACE + FACT) | 25 | Único que mede **qualidade de relatório + acurácia de citação** separadamente — formato próximo do retorno do Envelope | arXiv:2506.11763 |
| GAIA | 15 | Assistente geral: raciocínio + browsing + multimodal + ferramentas em tarefas reais | arXiv:2311.12983; HAL leaderboard |
| SimpleQA Verified | 15 | Factualidade curta e calibração de "não sei" | arXiv:2509.07968 |
| AA-LCR | 15 | Extrair/resumir documentos longos (docs de API, relatórios) | AA |

Gates: hallucination estrito (percentil do planejador, apertar para 15% se cobertura permitir); exigir capacidade de busca/extração no catálogo. Limites: BrowseComp/GAIA são formato de resposta curta exata, não relatório com fontes — por isso DeepResearch Bench entra com peso alto; GAIA público tem risco de vazamento/saturação em modelos novos, tratar com `n/d` quando o modelo não tiver execução comparável.

### Executor 1 (back-end/geral)

| Benchmark | Peso v1 | Por quê | Fonte |
|---|---:|---|---|
| FrontierCode-AA 2.0 | 30 | Repo real, critério "merge aceitável" por mantenedor | AA/Cognition |
| Terminal-Bench 4.1 | 25 | Loop de terminal: API, script, integração, depuração operacional | tbench.ai; AA |
| SWE-bench Pro | 20 | Tarefas long-horizon multi-arquivo, sucessor mais difícil do Verified | Scale, arXiv:2509.16941 |
| SWE-bench Verified | 10 | Clássico de bugfix com testes; peso baixo: saturação no topo (76–80%) e dependência de harness auditada na literatura | swebench.com; arXiv:2612.00693 |
| AA-LCR | 15 | Digerir repo/docs grandes antes de editar | AA |

Gates: tools obrigatório, contexto ≥ 200k, IFBench ≥ 50 (seguir handoff/escopo), hallucination relativo. LiveCodeBench (AA) só informativo: problema isolado não mede navegação de repo. Custo/latência contam (executor roda muitas vezes).

### Executor 2 (lógica pesada, refactor, debug difícil, segurança)

| Benchmark | Peso v1 | Por quê | Fonte |
|---|---:|---|---|
| SWE-bench Pro | 25 | Long-horizon e multi-arquivo de verdade | Scale |
| RefactorBench | 20 | Refatoração multi-arquivo artesanal com estado — o núcleo do papel | arXiv:2503.07832 (Microsoft) |
| FrontierCode-AA 2.0 | 20 | Qualidade de merge em repo real | AA |
| Terminal-Bench 4.1 | 15 | Debug operacional e investigação em terminal | AA |
| SecCodePLT | 10 | Geração de código inseguro + detecção/correção de vulnerabilidade, com execução | arXiv:2410.11096 (CyberSecEval, arXiv:2312.04724, como fonte secundária) |
| AA-LCR | 10 | Ler o sistema inteiro antes de mexer | AA |

Gates: hallucination mais estrito que nos demais (falso positivo de "seguro" é falha grave); IFBench ≥ 50. Limite: nenhum benchmark público mede revisão de segurança de diff com a granularidade da escada do orquestrador — o mini-benchmark local (patch explorável + regressão de segurança) é o desempate decisivo aqui.

### Executor 3 (front-end/UI/CSS/a11y/mídia — e apoio ao QA)

| Benchmark | Peso v1 | Por quê | Fonte |
|---|---:|---|---|
| WebDev Arena / Design Arena | 25 | Preferência humana cega sobre resultado **renderizado** (site/app/agente multi-arquivo) | LMArena/Arena.ai; DesignArena |
| ArtifactsBench | 25 | Renderização programática + screenshots temporais + juiz multimodal por tarefa: fidelidade visual **e** interatividade, reproduzível | arXiv:2507.04952 |
| WebGen-Bench | 15 | Geração de página web avaliada com e sem screenshot de referência | (via ArtifactsBench) |
| OSWorld + WebArena + ScreenSpot-Pro (composto) | 15 | Percepção/grounding de UI em screenshot — pré-requisito de UI viva e do uso mídia do papel | OSWorld; WebArena; ScreenSpot |
| Microsoft a11y-llm-eval | 10 | HTML acessível medido com axe-core em execução real | Microsoft (repo público) |
| IFBench | 10 | Seguir spec visual/restrições do handoff | AA |

Sem endpoint AA para front-end (sonda 404): a coleta é snapshot datado de arenas + ArtifactsBench/WebGen reproduzíveis, com cobertura declarada. Preferência de arena tem viés de estilo/popularidade — por isso ArtifactsBench (automatizado, multimodal) tem o mesmo peso. Gate preferencial (não eliminatório inicial): entrada de imagem no catálogo, porque o papel recebe prints/vídeo; registrar `multimodal: n/d` quando ausente.

### QA (sob demanda)

O QA do perfil atual é `deepseek-v4.1-flash#high`, mas a seleção deve comparar esse default **e** o modelo do exec-3 nos casos de UI — o mini-benchmark abaixo inclui os dois universos.

| Benchmark | Peso v1 | Por quê | Fonte |
|---|---:|---|---|
| SWT-Bench | 30 | Geração de teste de reprodução em repo real: sucesso = falha antes do fix, passa depois — exatamente o BRT | arXiv:2406.12952 |
| OSWorld + WebArena (composto) | 25 | Concluir/verificar fluxo em UI viva com estado final conferível | OSWorld; WebArena |
| A11yDetectBench | 15 | Detecção de problemas de acessibilidade por agente de browser (WCAG) | Microsoft Research |
| ScreenSpot-Pro | 10 | Grounding visual fino de elemento em screenshot | ScreenSpot |
| ArtifactsBench | 10 | Julgar fidelidade/interação do artefato renderizado (revisão visual) | arXiv:2507.04952 |
| IFBench | 10 | Disciplina de oráculo/formato de veredito (PASS/FAIL/BLOQUEADO) | AA |

Gates: hallucination estrito; **falso PASS em caso blocker reprova no mini-benchmark** independentemente do score web. Limite: nenhum benchmark público mede classificação APP_FAIL/TEST_FAIL/FLAKY nem a proibição de afrouxar asserção — isso só existe no mini local.

## Fontes consultadas (acesso 2026-12-24)

- Artificial Analysis — metodologia e endpoints JSON públicos: https://artificialanalysis.ai/methodology/intelligence-benchmarking ; páginas de avaliação (`ifbench`, `automationbench-aa`, `frontiercode-2-0`, índice de inteligência/coding). Endpoints sondados via `/api/evaluations/<slug>/models`.
- Anthropic, *Demystifying evals for AI agents*: https://www.anthropic.com/research/demystifying-evals-for-ai-agents
- OpenAI, *Testing Agent Skills Systematically with Evals*: https://developers.openai.com/blog/eval-skills
- OpenAI, BrowseComp: https://openai.com/index/browsecomp (arXiv:2504.12516)
- DeepResearch Bench (RACE/FACT), arXiv:2506.11763
- GAIA, arXiv:2311.12983; HAL GAIA leaderboard: https://hal.cs.princeton.edu/gaia
- SimpleQA Verified, arXiv:2509.07968
- τ²-Bench, arXiv:2506.07982; repo Sierra: https://github.com/sierra-research/tau2-bench ; https://taubench.com/
- AutomationBench, arXiv:2604.18934; https://github.com/zapier/AutomationBench
- BFCL V4, Berkeley: https://gorilla.cs.berkeley.edu/leaderboard.html
- Terminal-Bench: https://www.tbench.ai/ ; SWE-bench Verified: https://www.swebench.com/verified.html ; auditoria de harness leaderboard, arXiv:2612.00693
- SWE-bench Pro (Scale), arXiv:2509.16941: https://scale.com/research/swe_bench_pro
- RefactorBench, arXiv:2503.07832
- SecCodePLT, arXiv:2410.11096: https://seccodeplt.github.io ; CyberSecEval, arXiv:2312.04724
- WebDev Arena: https://arena.ai/blog/webdev-arena ; DesignArena: https://designarena.ai/leaderboard
- ArtifactsBench, arXiv:2507.04952: https://artifactsbenchmark.github.io
- OSWorld: https://osworld-v1.xlang.ai/
- Microsoft a11y-llm-eval: https://github.com/microsoft/a11y-llm-eval ; A11yDetectBench (Microsoft Research)
- SWT-Bench, arXiv:2406.12952: https://github.com/logic-star-ai/swt-bench
- Orquestração multi-agente (acompanhar, não primário): WorkflowArena arXiv:2611.12856; OrchBench arXiv:2607.25656; MS-Eval arXiv:2610.22869

## Próximo passo

Gerar por papel o shortlist Top 3–4 com estes pesos (coleta ao vivo, `as_of` registrado, `n/d` onde faltar) e desempatar com [`MINI-BENCHMARK.md`](MINI-BENCHMARK.md). Nenhum default muda sem mini-benchmark registrado.
