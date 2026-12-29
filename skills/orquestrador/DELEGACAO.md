# Delegação (referência do orquestrador)

Leitura para a conversa que planeja e delega. A prontidão da grade é feita pela skill `orquestrador`; aqui está o que vem depois.

## Papéis e especialização

- **Coordenador (`orquestrador`)**: despacha, cobra critérios, aplica a escada de escalonamento e consolida. Não edita código de produto; não navega na web.
- **Planejador (`<tN>-plan`, `planejador`)**: só para feature nova, decisão arquitetural ou falha estrutural/redesign. Lê o repo e produz spec + tickets em `docs/` e `.scratch/`; método e templates no perfil `planejador`. Nunca implementa código de produto.
- **Pesquisador (`<tN>-pesq`, `pesquisador`)**: isolado em `~/agentes/pesquisador`, sem acesso ao repo e sem shell; usa web (preferência `trawl_search`/`trawl_extract` / `tvly`, fallback `websearch`/`webfetch`) + próprio sandbox. Responde apenas a Envelope Fechado.
- **Executores (`<tN>-exec-1..3`)**: `exec-1` back-end/rotas/APIs/CLI/scripts/integrações/geral; `exec-2` lógica pesada/refatoração/debugging difícil/testes complexos/segurança; `exec-3` front-end/componentes/UI/CSS/responsividade/acessibilidade/mídia e **geração de mockups de aprovação** (em `docs/design/mockups/**`, sem código de produto) quando despachado pelo Orquestrador. Especialização é afinidade: redistribua testes/docs/mocks quando houver desequilíbrio. Método comum em [`IMPLEMENTACAO.md`](IMPLEMENTACAO.md).
- **QA (`<tN>-qa`, `qa`) — sob demanda**: valida a entrega com os testes do projeto, `vibetest` (intent tests/UX audit) e `vibetest-server` (auditoria de URL); quando o brief pedir, também faz revisão **read-only** de código em dois eixos (Standards + Spec). Cria/edita testes e artefatos de teste; nunca edita código de produto nem configuração do app. Falha reproduzida volta ao executor dono corrigir.

**MCPs disponíveis nos workers (válido para painéis subidos/reiniciados pelo helper atual):** `plan` sobe sem MCPs; `exec-1..3` só com `context7`; `qa` com `context7` + `playwright` (`pesq` na config isolada). Não escreva brief exigindo MCP `paper`, `stitch`, `gmail`, `drive` ou `grafana` dentro de um worker: mockups/Stitch no `exec-3` usam `scripts/stitch_mockup.py` via shell; qualquer MCP fora da allowlist fica com o coordenador (que roda na sessão principal/service compartilhado).

## Planejamento (gate → spec → tickets)

1. **Gate de entrada:**
   - Ideia/decisão ainda aberta → **entreviste o usuário antes** (`grilling`/`question`/`discovery`); o planejador não adivinha.
   - **Gate visual de UI (antes de planejador ou handoff de UI):**
     - **Exige mockup aprovado:** tela nova, redesign, ou mudança de layout, hierarquia, fluxo entre telas ou navegação. Precisa existir `docs/design/mockups/<T-id>/final.png` + SHA-256 + `contrato.md` (escolha `A`/`B`/`mistura A+B` confirmada + viewports + decisões escritas) **antes** de despachar ao planejador ou ao executor. Se ainda não existir, rode o subfluxo **Mockup de aprovação na grade Herdr** (seção abaixo). Demanda grande de produto com discovery formal segue a skill `discovery` (que já aplica o mesmo protocolo).
     - **Reutiliza mockup vigente (não gera outro):** ajuste pontual (texto/copy sem mudar hierarquia, cor de token já existente, bug de lógica/estado, espaçamento fino sem mudar composição) em tela que já tem `final.png` aprovado → referencie o `final.png` vigente (path + SHA-256 + `contrato.md`) e a mudança pontual no handoff, sem gerar candidatos novos. Se a tela brownfield não tiver mockup prévio e o ajuste for só pontual/corretivo, não bloqueie pela falta de mockup: referencie o comportamento/estado esperado no aceite.
   - Mudança que cabe em uma janela/contexto e tem seam clara → pule spec/tickets e despache direto ao executor pelo handoff (respeitado o gate visual acima).
   - Feature nova que atravessa mais de uma sessão/contexto, decisão arquitetural ou falha estrutural/redesign → planejador (`<tN>-plan`) (respeitado o gate visual acima).
2. **Brief:** envie por `herdr-prompt <tN>-plan <arquivo|->` (sem `--wait`) o contexto já decidido, neste template:
   ```text
   Objetivo: <resultado verificável em uma frase>
   Repo/base: <repo, commit/branch/worktree e caminho esperado da feature>
   Decisões tomadas: <decisões fechadas e origem: brief/repo/GLOSSARY/ADR>
   Decisões em aberto: <"nenhuma" ou lista; não planeje até resolver com o usuário>
   GLOSSARY/ADRs: <termos e ADRs aplicáveis>
   Seams acordadas: <seam(s) confirmada(s) para teste, ou "propor ao Orquestrador">
   Mockups/Contrato visual: <paths de final.png + SHA-256 + contrato.md + viewports por T<n> | N/A sem UI>
   Restrições/NÃO fazer: <escopo proibido, dependências, arquivos intocáveis>
   Saída esperada: <.scratch/<feature>/spec.md e issues/NN-*.md (ou docs/specs/<slug>.md)>
   ```
   - **Brief seguro:** escreva o brief em arquivo temporário (`cat > /tmp/brief.txt <<'EOF' ... EOF`) ou stdin (`cat <<'EOF' | herdr-prompt <papel> -`) e envie via `herdr-prompt`. Nunca passe brief com crases/`$`/aspas dentro de aspas duplas de shell: o bash expande crases antes do Herdr receber.
   - **Decisão não se inventa:** o planejador registra apenas decisões já tomadas; instrução genérica do tipo “decida o mínimo” não autoriza adivinhar. Resolva `Decisões em aberto` com o usuário antes de despachar; falta de decisão depois vira pergunta objetiva do planejador.
3. **Spec (`to-spec`):** o planejador sintetiza a spec como **registro de decisão** em `.scratch/<feature>/spec.md` (ou `docs/specs/<slug>.md`), seguindo o template do perfil `planejador` (Problem/Solution/User Stories/Implementation Decisions/Testing Decisions/Out of Scope; Further Notes opcional — mais `## Telas e Contrato Visual` quando houver UI), com o vocabulário do projeto (`GLOSSARY.md`/ADRs). Quando houver UI, a seção `## Telas e Contrato Visual` referencia por `T<n>` o `final.png` (path + SHA-256), `contrato.md`, viewports e estados aprovados — sem reinventar layout nem promover sugestões `Then` do review a requisito (só entram se o usuário as tiver decidido). Se as seams já vieram no brief, use-as; se não, o planejador devolve a proposta de seam e aguarda confirmação explícita do Orquestrador — apresente ao usuário e devolva a confirmação antes de liberar a escrita da spec. Dúvida externa vira Envelope Fechado ao pesquisador.
4. **Tickets (`to-tickets`):** o planejador quebra a spec em `.scratch/<feature>/issues/NN-<slug>.md` (um arquivo por ticket, ordem de dependência), seguindo o método do perfil `planejador`. Checklist de revisão do coordenador:
   - **Gate estrutural antes do quiz:** rode `python3 ~/.config/opencode/skills/orquestrador/scripts/check_planner_output.py --repo <repo> --feature-dir <dir>`; se `FAIL`, devolva a saída ao planejador e não abra o quiz;
   - **UI rastreia mockup:** tickets que tocam tela `T<n>` citam `Mockup aprovado` (`final.png` + SHA-256 + viewports) e trazem critério de aceite visual falsificável (screenshot nos viewports de referência comparado à composição/hierarquia/estados do mockup, não pixel-diff cego);
   - **tracer bullet vertical**, demoável/verificável sozinho, dimensionado para uma janela fresca (~150k tokens);
   - `Blocked by` real (blockers primeiro; frontier = tickets com blockers concluídos);
   - `Demo path`, `Seams`, `TDD plan`, `Scope out` e critérios de aceite **falsificáveis já no commit base** (falham antes do trabalho e não dependem de outro ticket);
   - prefactor primeiro quando necessário; wide refactor como `expand → migrate em batches → contract`;
   - sem fatiamento horizontal (um ticket por camada) nem over-decomposition.
5. **Quiz antes de despachar:** apresente ao usuário a lista numerada (título / Blocked by / o que entrega / Demo path) e confirme granularidade, edges e merge/split. Despache depois da aprovação explícita.
6. **Uso:** despache **um ticket por rodada/contexto**, apenas da frontier e com escopos disjuntos; envie o ticket/ponteiro + handoff **verbatim**. Brief ambíguo, pergunta aberta ou descoberta que muda a spec → devolva ao planejador/usuário antes de seguir.

**Critério de conclusão:** gate estrutural PASS + spec e tickets aprovados no quiz (ou decisão justificada de ir direto ao executor), com seams acordadas, blocking edges, demo path e critério de aceite falsificável.

**Modelos do Planejador (2026-12-24):** principal `opencode-go/kimi-k3.2-flash#max` (variante fixada explicitamente; não usar `#high`); fallback de escalonamento `opencode-go/kimi-k3.1-pro#max` para decisões arquiteturais/redesign ou quando a primeira spec falhar (`herdr-opencode-worker --role plan --alt`). Trocas futuras exigem `ranking-planejador` + mini-benchmark interno (`~/.config/opencode/skills/ranking-planejador/MINI-BENCHMARK.md`) registrados.

### Mockup de aprovação na grade Herdr (quando o gate visual exigir e faltar `final.png`)

O coordenador (`orquestrador`) tem `edit` e `shell` restritos: **não gere mockup inline nem escreva `contrato.md` com as próprias mãos**. Geração, edição, `cp`/`pull` e escrita em `docs/design/mockups/**` rodam no painel **`<tN>-exec-3`** (tem `shell`/`edit` liberados e afinidade UI); a entrevista curta e a **aprovação humana** ficam no coordenador com o usuário. Se a grade Herdr estiver indisponível, delegue a um subagente `frontend-designer` (ou `general`) com o mesmo contrato.

1. **Enquadramento com o usuário (coordenador):** só pergunte o que ambiente/DS/brief não respondem (≤5 perguntas no subpasso inteiro, formato `❓ Qn` + `➡️ Recomendação`, conforme `~/.config/opencode/skills/discovery/references/visual.md` §2): viewports CSS de referência (ex.: `1440x900` e/ou `390x844`), decisão de relance da tela, DS/tokens herdados (paths e valores hex/fontes) ou estética desejada, anti-referências e estados/comportamentos essenciais. O que já está no repo/brief é fato — registre, não pergunte.
2. **Brief visual para `<tN>-exec-3`** (aplique o gate de contexto `herdr-agents --contexts` antes; envie via `herdr-prompt <tN>-exec-3 -` com stdin/arquivo, sem expansão de shell):

   ```text
   Objetivo: produzir os candidatos de mockup (opcao-a e opcao-b) das telas <T1..Tk — nome e objetivo em 1 linha cada>, com review design-craft, SEM marcar nada como aprovado.
   Posse exclusiva de escrita: docs/design/mockups/** e arquivos temporários em /tmp. PROIBIDO editar código de produto, tokens/config do app ou qualquer arquivo fora disso.
   Contexto decidido: <pergunta-guia/dor, quem usa e contexto, viewports CSS de referência, DS herdado e paths de tokens/componentes + valores hex/fontes, estética e anti-referências, comportamentos e estados essenciais, dados fictícios em pt-BR — ZERO PII real ou segredos>.
   Protocolo obrigatório (leia antes de executar e siga integralmente): ~/.config/opencode/skills/discovery/references/visual.md (§3 a §5 e §8 a §11).
   Execução:
   - Gerador padrão Stitch via `python3 ~/.config/opencode/skills/discovery/scripts/stitch_mockup.py` (timeout de shell >= 400000 ms por chamada). Crie 1 projeto Stitch para a demanda e reutilize em todas as telas; suba `DESIGN.md` curto do DS herdado quando houver (`upload-design-md`), passe tokens hex/fontes no prompt e `--design-system` nas telas seguintes; grave project_id, project_url, design_system_refs e os screen_id/screen_name de cada versão.
   - Dois candidatos A e B por tela com mesmo conteúdo fictício e viewports equivalentes, diferindo em >=2 decisões estruturais (layout, hierarquia, navegação). Olhe o PNG de B para confirmar que não é só troca de cor/tema.
   - Carregue a skill `design-craft` (leia `references/design-review-rubric.md` e `references/anti-slop-checklist.md` dela) e abra cada PNG com `read` (ou `see_image` se seu modelo não tiver visão). Por candidato: relatório `Take / Keep / Fix first (os 3 que mais importam) / Then` e 1 passada de `edit` aplicando só Fix first objetivos compatíveis com o DS (faça backup local do PNG antes; reabra o PNG pós-edit; se degradar, reverta com `cp` do backup sem nova geração). Precedência: DS herdado/tokens + decisões do grilling > design-craft > gerador. Não aplique `Then`.
   - Se `stitch_mockup.py` sair com exit 3 (`fallback_recommended: true` — sem cota/chave): registre o motivo e caia automaticamente para fallback local HTML single-file + screenshot `google-chrome --headless` nos viewports (visual.md §9), mantendo review `design-craft` e 1 passada de ajuste no HTML. Em exit 2 sem telas, NÃO repita geração às cegas: reporte erro e screen_ids conhecidos.
   - Escreva `docs/design/mockups/<T-id>/contrato.md` com `status: aguardando-escolha`, contexto, viewports, decisões escritas propostas, relatórios Take/Keep/Fix first/Then, Fix first aplicados/revertidos, IDs/URLs Stitch e SHA-256 atuais de `opcao-a.png` e `opcao-b.png`. NÃO crie `final.png` nesta etapa. Não faça commit.
   Retorno esperado: por T<n>, paths locais de `opcao-a.png` e `opcao-b.png`, sha256 de cada, `project_url` (ou "fallback local" + motivo), relatório Take / Keep / Fix first / Then (com nota do que já foi aplicado), viewports e proposta de decisões escritas — ou dúvidas objetivas se faltar decisão. Você não fala com o usuário; o Orquestrador conduz a aprovação.
   ```

3. **Gate humano no coordenador (obrigatório):** confira que os PNGs existem (`test -f <path>`) e apresente ao usuário **paths locais + `project_url` + relatórios `Take / Keep / Fix first / Then`** de A e B (o usuário abre os PNGs localmente ou no link do Stitch; veja também com `read`/`see_image` quando quiser conferir antes de apresentar). Colha com `question` a escolha por tela: `A`, `B`, `mistura A+B` (especificando quais decisões vieram de cada) ou `rejeição`.
4. **Fechamento da escolha (sempre via `exec-3`, sem gerador em cópia simples):**
   - **`A` ou `B` puro:** dispatch curto ao `<tN>-exec-3` com a escolha registrada (`T1=A`, `T2=B`...) para ele copiar localmente (`cp opcao-<x>.png final.png` e `cp opcao-<x>.html final.html` quando houver HTML) **sem chamar Stitch**, atualizar `contrato.md` para `status: aprovado` com a escolha e o `sha256` real de `final.png` (conferido com `sha256sum`). Como o `final.png` é byte a byte o PNG mostrado, essa cópia não exige nova aprovação.
   - **`mistura A+B`:** dispatch ao `<tN>-exec-3` com as decisões exatas do usuário para gerar `mistura.png`/`mistura.html` (1 `edit` no Stitch a partir da base indicada, ou edição de HTML no fallback) **sem tocar em `final.png`**; apresente o novo `mistura.png` + SHA-256 ao usuário e peça confirmação explícita. Confirmada, novo dispatch curto ao `exec-3` promove `mistura` → `final` por `cp` e atualiza SHA-256/`contrato.md` (nova tentativa de mistura só com aval do usuário, pois consome cota).
   - **`rejeição`:** não avance para planejador/executor daquela tela; entenda o que mudou e peça aval explícito antes de nova rodada de candidatos (consome cota diária do Stitch).
   - **Usuário editou manualmente no Stitch:** quando pedir "puxa a tela `<screen_id>`", envie ao `<tN>-exec-3` dispatch com `stitch_mockup.py pull` gravando `docs/design/mockups/<T-id>/puxado-do-stitch.png` (`visual.md` §11); mostre o PNG baixado e só com confirmação explícita do usuário ele copia para `final.png` e atualiza `sha256`/`screen_id`/`contrato.md`.
   - Em todos os fechamentos: **commit proibido** sem pedido explícito do usuário. `git add docs/design/mockups` (somente esse path) só com staging autorizado pelo usuário.
5. **Saída do gate:** com `final.png` + SHA-256 + `contrato.md` aprovados por tela, siga para planejador ou despacho direto incluindo `Mockups/Contrato visual` (ou `Mockup aprovado`) nos briefs. Se a demanda veio de `discovery`/`devspec`, o `final.png` e SHA-256 do handoff/Apêndice A são a fonte — não gere mockups paralelos divergentes.

## Contrato de Handoff (5 campos + extensão spec/ticket)

Template do brief do coordenador para executor:

```text
Objetivo: <o que deve existir ao final, em uma frase verificável>
Arquivos permitidos (posse exclusiva): <arquivos/diretórios>
Critério de aceite: <comando exato de teste/lint/typecheck/build>
O que NÃO mexer: <áreas proibidas e restrições>
Retorno esperado: relatório completo em /tmp/opencode/<ticket>-relatorio.md (tabelas/diffs/evidências); no chat só status + caminho do arquivo + resumo curto (3-6 linhas, sem tabelas)
```

Quando a tarefa vier de spec/ticket, acrescente:

```text
Spec/Ticket: <caminho(s)> | Demo path: <...>
Blocked by: <tickets concluídos ou "nenhum">
Seams acordadas: <seam(s) públicas onde o teste observa comportamento>
TDD plan: <teste vermelho na seam → implementação mínima → camadas aplicáveis>
Política de commit/branch: <não commitar (padrão) | branchX/worktreeY>
```

Quando o ticket/handoff tocar UI com mockup aprovado (vindo de spec ou de mockup vigente reutilizado), acrescente também:

```text
Mockup aprovado: <path do final.png + SHA-256 + viewports CSS de referência + path do contrato.md>
```

Nunca despache dois executores em paralelo sobre o mesmo arquivo ou diretório, nem ticket bloqueado. O coordenador não implementa a fatia; o executor executa o plano decidido — ambiguidade ou descoberta que invalide a spec volta ao coordenador/planejador antes de continuar.

Reproduzir falha de CI localmente (gate backend, briefs de executor e QA): `/home/marco/projects/fretes/scripts/repro-ci-backend.sh` (`--only "tests/... -k expr"` para um teste).

## QA sob demanda (validação)

O QA não faz parte da grade fixa de 6 painéis e não sobe na prontidão. O coordenador o aciona quando há entrega para validar.

1. **Gate:** acione o QA quando a entrega mexer em comportamento, UI, API/rota ou integração, ou quando o aceite depender de execução viva (teste de tela, URL, auditoria). Docs/config sem comportamento observável dispensam QA.
2. **Subir (reutilize primeiro):** se `herdr agent list` mostrar `<tN>-qa` vivo, pule para o dispatch (aplicando o gate de contexto). Senão crie uma **aba própria** para não alterar a grade 2x2:
   ```bash
   QA_JSON=$(herdr tab create --workspace "$HERDR_WORKSPACE_ID" --cwd "$PWD" --label "<tN>-qa")
   QA_PANE=$(printf '%s' "$QA_JSON" | jq -r '.result.root_pane.pane_id // .result.root_pane')
   QA_TAB=$(printf '%s' "$QA_JSON" | jq -r '.result.tab.tab_id // .result.tab')
   herdr-opencode-worker --pane "$QA_PANE" --name "<tN>-qa" --role qa --cwd "$PWD"
   ```
   Se houver painel `shell livre` disponível e o usuário preferir reaproveitar, use-o; a grade fixa não pode ganhar um 7º painel. Nome já vivo → sufixo numérico (`<tN>-qa-2`). Confira `QA · Modelo · variante` em `herdr agent read <tN>-qa --source visible --lines 40`; falha → **Divergência**. Em análise visual/UX, `--role qa --alt` troca para `MiMo-V2.6-Pro#medium`.
3. **Brief do QA** (via `herdr-prompt <tN>-qa <arquivo|->`, sem expansão de shell):

   ```text
   Objetivo: <o que validar + comportamento observável que separa PASS de FAIL (oráculo)>
   Alvo e acesso: <URL/ambiente/como subir; seed/fixtures/dados próprios; credenciais sem segredos; usar vibetest-server se aplicável>
   Comandos e escopo: <testes do projeto + camada vibetest/vibetest-server; diretórios de teste permitidos>
   Mockup aprovado (quando houver UI com mockup): <path do final.png + SHA-256 + viewports CSS de referência | N/A>
   O que NÃO fazer: <não editar código de produto; não usar prod/destrutivo sem autorização; nada de segredos/PII no retorno>
   Retorno esperado: PASS|FAIL|BLOQUEADO; oráculo, comandos e evidências; classificação APP_FAIL/TEST_FAIL/FLAKY; repro mínimo/BRT com arquivo:linha e executor sugerido; arquivos de teste alterados
   ```

   O brief nunca carrega `VIBETEST_TOKEN`, `OPENROUTER_API_KEY` ou senhas: o QA lê o que estiver no ambiente do serviço. Critérios de desenho, flaky, BRT e evidência estão em [`QA-PLAYBOOK.md`](QA-PLAYBOOK.md).
4. **Ciclo:** `FAIL` → o coordenador devolve cada falha ao executor dono (escada, degrau 1) com a evidência do QA; corrigida, o QA reexecuta o mesmo caso/auditoria. `PASS` → consolide com a evidência. `BLOQUEADO` (alvo inacessível, credencial ausente) → consulte o usuário.
5. **Ciclo de vida:** a aba `<tN>-qa` é criada pelo coordenador; ao fim da rodada recebe `/new` como os demais e fica zerada para o próximo dispatch. Se não for mais usar, feche apenas a aba que você criou (`herdr tab close <tab_id>`).

**Critério de conclusão:** QA executou o que o brief pedia, reportou PASS/FAIL com evidência reproduzível, falhas voltaram ao executor dono e a aba `<tN>-qa` terminou zerada (ou fechada).

## Revisão de entrega (`code-review` sob demanda)

Gate antes de consolidar ticket/marco com mudança de comportamento, API, UI ou integração (docs/config sem comportamento observável dispensam). O revisor é sempre um contexto fresco que **não escreveu aquele código** e atua **read-only**; o método dos dois eixos (Standards + Spec) está em [`QA-PLAYBOOK.md`](QA-PLAYBOOK.md) §9.

1. **Onde rodar:** prefira reutilizar a aba `<tN>-qa` quando o QA já foi acionado, com brief de revisão; alternativa: um executor de família diferente, após `/new`, com brief de revisão. A grade fixa continua com 6 painéis.
2. **Brief de revisão:** fixed point (commit/branch/tag base), caminho da spec/ticket de origem (ou "sem spec") e retorno curto (`Status`, `Fixed point`, `Spec`, achados por eixo com severidade e `arquivo:linha`). O revisor não edita produto.
3. **Ciclo:** achado de código volta ao executor dono corrigir (escada, degrau 1); depois re-revisar no fixed point atualizado. Achado **mecânico** de padrão vira check determinístico (lint/teste/pre-commit/CI); achado de **julgamento** vira regra em `CODING_STANDARDS.md` para o revisor ler.
4. **Critério de conclusão:** dois eixos reportados (ou "sem spec"), achados acionáveis com evidência e `arquivo:linha`, correções devolvidas ao dono e nenhum código de produto editado pelo revisor.

## Retro (melhoria do ambiente, sob pedido)

Ao fim de marco relevante ou quando a sessão foi mais difícil que o normal, o coordenador pode oferecer/rodar um retro. O objetivo é melhorar o **ambiente** do agente, não o código da entrega.

1. **Quem executa:** o usuário pode rodar `/retro` (skill `retro` é user-invoked), ou o coordenador delega a um executor limpo (após `/new`/painel livre) um brief para ler a sessão via `opencode session export <sessionID> [--sanitize]` e **apenas propor** candidatos. O coordenador não lê o log diretamente.
2. **Evidência obrigatória:** cada candidato aponta um momento concreto da sessão; conselho genérico ou sem rastro na sessão é descartado.
3. **Categorias e destino:**
   - erro mecânico → check determinístico (lint, teste, pre-commit, CI);
   - erro de julgamento que o revisor deixou passar → regra em `CODING_STANDARDS.md` (para o revisor, não para o implementador);
   - navegação lenta → navigation pointer;
   - `AGENTS.md`/`CLAUDE.md` grande → mover steering para standards/checks e remover no-ops;
   - chamada de ferramenta caríssima → simplificar/substituir;
   - informação inacessível → ampliar acesso read-only/tee de logs.
4. **Aprovação humana:** o coordenador apresenta os candidatos ordenados por severidade e o usuário aprova; só então a edição vira um handoff normal no repo de skills/docs alvo, com validação pelos checks.
5. **Critério de conclusão:** candidatos rastreáveis à sessão apresentados com evidência e decisão do usuário registrada; alterações aplicadas apenas após aprovação.

## Envelope Fechado (pesquisa externa)

Use quando houver dúvida de documentação/versão de biblioteca/API/mercado/CVE/trade-off. O coordenador ou o planejador monta e o coordenador envia ao `<tN>-pesq` via `herdr agent prompt <tN>-pesq "<envelope>"`.

Template:

```text
Stack/versões (abstrato): <...>
Restrição técnica: <...>
Pergunta objetiva: <...>
```

**Conteúdo proibido:** trechos de código proprietário, nomes internos de cliente/negócio, caminhos locais, `.env`/segredos ou histórico completo da conversa. Envelope com conteúdo proibido volta ao pesquisador pedindo versão sanitizada.

**Retorno do pesquisador:** recomendação direta; alternativas com prós/contras; versões/fontes verificadas; riscos/limitações. Se a questão exigir trade-off arquitetural crítico ou houver baixa confiança, o pesquisador sinaliza escalar de `MiniMax M3.1 Flash` para `MiniMax-M3#thinking` (pelo painel `<tN>-pesq`, `--role pesq --alt`).

**Critério de conclusão:** recomendação direta com fontes verificadas, alternativas e riscos; pergunta respondida sem contexto do projeto.

## Fan-out / fan-in

0. **Gate de contexto (antes de qualquer dispatch):** rode `herdr-agents --contexts` — painel marcado `!` (≥150K) ou com contexto não relacionado recebe `herdr agent prompt <papel> "/new"` (sem `--wait`, confirme a tela limpa) antes do brief; nunca acumule sobre histórico no limite. Se o nome sumir do `herdr agent list` após o `/new`, enderece o painel pelo `pane_id` nos prompts seguintes.
1. **Fan-out:** `herdr-prompt <papel> <arquivo|->` (sem `--wait`) em paralelo, até 3 executores e o QA sob demanda. Despache apenas tickets da **frontier** (Blocked by concluídos), com escopos disjuntos; cada handoff leva os campos obrigatórios (ou o brief do QA) e pode lembrar que o controle do `herdr` é exclusivo do painel coordenador. Use arquivo/stdin para preservar crases, `$` e aspas do brief. Se um executor retornar pergunta/descoberta que mude a spec, resolva com o usuário/planejador antes de continuar e só então libere os tickets que dependiam dela.
2. **Fan-in:** confirme `working`/`blocked` em `herdr agent list` e aguarde as frentes com `herdr-wait --timeout 600000 <papéis...>` (0=settled, 1=timeout, 3=blocked, 4=herdr server indisponível; nada de loop manual com jq/sleep) — o Herdr não notifica sozinho. Inclua `<tN>-qa` quando acionado. Retorne antes só com pedido explícito de acompanhamento em background.
   - **Relatório em arquivo:** o worker escreve o relatório completo em `/tmp/opencode/<ticket>-relatorio.md` e retorna no chat só status + caminho + resumo curto (3-6 linhas), porque tabelas são cortadas pela largura do painel; leia o arquivo no fan-in (`herdr agent read` fica como fallback para entregas curtas).
   - `blocked`: leia `--source visible` e consulte o usuário antes de responder o diálogo.
   - `agent_prompt_stalled`, `timeout` ou `unknown`: leia `herdr agent get <papel>` e `--source visible`; reenvie no máximo 1 vez, e só com confirmação de que o prompt não entrou.
   - Falha ou rate-limit: consulte o usuário antes de trocar CLI ou modelo.
   - Contexto do worker perto do fim da janela: `herdr agent prompt <papel> "/new"` e reenvie o handoff da frente, em vez de seguir acumulando.

**Critério de conclusão:** todas as frentes em `idle`/`done` com entrega reportada.

## Escada de Escalonamento

Aplique sempre o degrau mais barato capaz de resolver:

1. **Erro 1 (teste/QA):** o próprio executor dono corrige usando o log do teste/build; falha reproduzida pelo QA volta ao executor dono com a evidência antes de nova rodada do QA.
2. **Erro 2:** troca lateral para outro executor de família diferente (ex.: `DeepSeek` ↔ `GLM`, ou revisão rápida com `MiMo-V2.6-Flash`), dentro do mesmo escopo autorizado.
3. **Revisão de segurança:** em auth, permissões, pagamentos, webhooks, parsing de entrada externa e sanitização/injeção, rodar revisão com `MiMo-V2.6-Pro` no painel `<tN>-exec-2` antes do merge (troca de modelo do painel conforme seção abaixo).
4. **Dúvida externa:** enviar Envelope Fechado ao pesquisador (`MiniMax M3.1 Flash` primeiro; `MiniMax-M3#thinking` só em decisão crítica ou baixa confiança).
5. **Falha estrutural ou redesign:** somente aqui acionar o planejador de novo para replanejar a fatia; para decisão arquitetural/redesign ou falha da primeira spec, use o fallback de escalonamento do Planejador (`herdr-opencode-worker --role plan --alt`, `kimi-k3.1-pro#max`). Em falha visual/UX persistente, alterne o QA para `--role qa --alt` (`MiMo-V2.6-Pro#medium`) antes de escalar.

## Troca de modelo no mesmo painel e proteção de cota

- **Mesmo painel, sem painel extra:** encerre o agente com `herdr agent prompt <nome> "/exit"`, confirme o prompt do shell via `herdr pane read <pane_id> --source visible` e aguarde o nome sair de `herdr agent list` (evita `agent_name_taken` por alguns segundos); então rode o helper no mesmo painel/nome com o papel desejado:
  ```bash
  herdr-opencode-worker --pane <id> --name <tN>-<papel> --role <papel> [--alt]
  ```
  `--alt` seleciona o modelo secundário do papel (tabela de alvos em [`SKILL.md`](SKILL.md)): `plan` = fallback `kimi-k3.1-pro#max`; `pesq` = thinking; `exec-2` = revisão de segurança; `qa` = análise visual/UX; `exec-1`/`exec-3` = fallback/mídia.
- **Coordenador (sessão atual):** troque manualmente com `/models` no TUI; alvo na tabela de [`SKILL.md`](SKILL.md).
- **Provedor fora (HTTP 404/`blocked` já na 1ª resposta):** encerre com `/exit`, aguarde o nome sair de `herdr agent list`, suba o helper com `--alt` no mesmo painel/nome e confirme Label·Modelo·variante na tela antes de redespachar; se o `--alt` também falhar, consulte o usuário (cota/indisponibilidade regional) em vez de trocar de CLI por conta própria.
- **Cota:** consulte `opencode api get /api/experimental/usage/limits` (retorna `go.rolling`, `go.weekly`, `go.monthly` com `percent`/`limited`/`resetsAt`, `budgets` e `usageURL`). Referências: janela de 5h = 20% do mensal; semanal = 50% do mensal, reset segunda 00:00 UTC; `opencode.allowance` é campo da API de inferência, não chave de config.
- **Variantes permitidas:** use `low`/`medium`/`high` em `MiMo-V2.6`, `low`/`high` em `GLM-5.3-Flash` e `low`/`medium` em `Qwen3.8 Flash`; descarte sufixos `-fast` e modelos MiMo descontinuados.

## Tarefas cross-repo (skills/outros repos)

- O `cwd` padrão dos painéis é o repositório da sessão. Os perfis `planejador` e `exec-1..3` têm `external_directory` liberado para `/home/marco/projects/esteira-dev/**` e `/home/marco/projects/opencode-skills/**` (leitura no planejador; leitura/escrita nos executores).
- Para tarefas nesses dois repos, despache normalmente com posse exclusiva em paths absolutos; não é preciso editar perfil nem reiniciar painel.
- Para outro repositório fora desses dois: adicione o par `external_directory allow` no perfil (`~/.config/opencode/agents/<papel>.md`, symlink para `skills/orquestrador/agents/`) e reinicie o painel (`/exit` → aguarde sair de `herdr agent list` → `herdr-opencode-worker ...`), ou suba a grade com `--cwd` apontando para o repo alvo.
- Atualizações de perfil só valem após reiniciar o painel (perfil carregado no startup do worker).

## Verificação e manutenção

1. Leia cada entrega em `/tmp/opencode/<ticket>-relatorio.md`; use `herdr agent read <papel> --source recent-unwrapped --lines 120` como fallback para entregas curtas (ou arquivo temporário, conforme `herdr/SKILL.md`, se vier cortada). Para visão compacta dos painéis use `herdr-agents` (ou `herdr-agents --all`).
2. Valide as alterações de código (`git status`, `git diff` ou testes) antes de consolidar ao usuário.
3. **`/new` de fim de rodada:** para cada agente usado na rodada (planejador, pesquisador, executores e QA `<tN>-qa`), envie `herdr agent prompt <papel> "/new"` (sem `--wait`) e confirme a tela limpa via `--source visible`. Os painéis ficam abertos e zerados — se o nome sumir da listagem após o `/new`, siga endereçando o painel pelo `pane_id`.
4. Worktrees temporários (quando usados em iteração futura) só podem ser removidos após merge e quando nenhum painel aberto operar dentro deles; caso contrário, informe o caminho remanescente.

**Critério de conclusão:** entregas validadas e consolidadas, com planejador, pesquisador e 3 executores abertos e zerados via `/new`; QA usado na rodada também zerado (`<tN>-qa`).
