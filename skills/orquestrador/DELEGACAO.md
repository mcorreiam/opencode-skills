# Delegação (referência do orquestrador)

Leitura para a conversa que planeja e delega. A prontidão da grade é feita pela skill `orquestrador`; aqui está o que vem depois.

## Papéis e especialização

- **Coordenador (`orquestrador`)**: despacha, cobra critérios, aplica a escada de escalonamento e consolida. Não edita código de produto; não navega na web.
- **Planejador (`<tN>-plan`, `planejador`)**: só para feature nova, decisão arquitetural ou falha estrutural/redesign. Lê o repo e escreve apenas specs/docs (`docs/`, `.scratch/`); nunca implementa código de produto.
- **Pesquisador (`<tN>-pesq`, `pesquisador`)**: isolado em `~/agentes/pesquisador`, sem acesso ao repo e sem shell; só web (preferência `trawl_search`/`trawl_extract` / `tvly`, fallback `websearch`/`webfetch`) + próprio sandbox. Responde apenas Envelope Fechado.
- **Executores (`<tN>-exec-1..3`)**: `exec-1` back-end/rotas/APIs/CLI/scripts/integrações/geral; `exec-2` lógica pesada/refatoração/debugging difícil/testes complexos/segurança; `exec-3` front-end/componentes/UI/CSS/responsividade/acessibilidade/mídia. Especialização é afinidade, não trava rígida: o coordenador pode redistribuir testes/docs/mocks se houver desequilíbrio.
- **QA (`<tN>-qa`, `qa`) — sob demanda**: valida uma entrega com os testes do projeto, `vibetest` (intent tests/UX audit) e `vibetest-server` (auditoria de URL). Cria/edita testes e artefatos de teste; **nunca** edita código de produto nem configuração do app. Falha reproduzida volta ao executor dono corrigir.

## Planejamento

1. **Gate:** use o planejador quando a tarefa pedir **≥2 frentes independentes**, feature nova, decisão arquitetural ou travamento estrutural; com uma frente só, delegue direto a um executor.
2. **Prompt:** `herdr-prompt <tN>-plan <arquivo|->` (lê o brief de arquivo ou stdin e chama `herdr agent prompt` sem `--wait`; sem expansão de shell) com objetivo, contexto do repo e restrições. O planejador opera em leitura (exceto specs/docs) e devolve fatias verticais pequenas.
   - **Brief seguro:** escreva o brief em arquivo temporário (`cat > /tmp/brief.txt <<'EOF' ... EOF`) ou stdin (`cat <<'EOF' | herdr-prompt <papel> -`) e envie via `herdr-prompt`. Nunca passe brief com crases/`$`/aspas dentro de aspas duplas de shell: o bash expande crases antes do Herdr receber.
3. **Saída:** para cada tarefa: executor sugerido, posse exclusiva de arquivos/diretórios, dependências e comando objetivo de aceite (teste/lint/typecheck/build). Aponte arquivos e linhas (`arquivo:linha`) em vez de colar o texto integral de um review.
4. **Uso:** envie cada fatia **verbatim** ao executor. Brief ambíguo ou incompleto → devolva ao planejador ou consulte o usuário.

**Critério de conclusão:** fatias pequenas com executor sugerido, posse exclusiva, dependência e critério verificável de pronto.

## Contrato de Handoff (5 campos obrigatórios)

Todo brief do coordenador para executor deve conter exatamente:

1. **Objetivo** — o que deve existir ao final, em uma frase verificável.
2. **Arquivos permitidos** — lista de arquivos/diretórios com posse exclusiva do executor.
3. **Critério de aceite** — comando exato de teste/lint/typecheck/build que comprova o pronto.
4. **O que NÃO mexer** — arquivos/diretórios/áreas proibidos e restrições da fatia.
5. **Retorno esperado** — status, arquivos alterados, resumo curto do diff e saída resumida do comando de aceite.

Template:

```text
Objetivo: <...>
Arquivos permitidos (posse exclusiva): <...>
Critério de aceite: <comando exato>
O que NÃO mexer: <...>
Retorno esperado: status; arquivos alterados; resumo do diff; saída resumida do aceite
```

Nunca despache dois executores em paralelo sobre o mesmo arquivo ou diretório. O coordenador não implementa a fatia.

## QA sob demanda (testes)

O QA não faz parte da grade fixa de 6 painéis e não sobe na prontidão. O coordenador o aciona quando há entrega para validar.

1. **Gate:** acione o QA quando a entrega de um executor mexer em comportamento, UI, API/rota ou integração, ou quando o aceite depender de execução viva (teste de tela, URL, auditoria). Não acione para mudança só de docs/config sem comportamento observável.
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
   O que NÃO fazer: <não editar código de produto; não usar prod/destrutivo sem autorização; nada de segredos/PII no retorno>
   Retorno esperado: PASS|FAIL|BLOQUEADO; oráculo, comandos e evidências; classificação APP_FAIL/TEST_FAIL/FLAKY; repro mínimo/BRT com arquivo:linha e executor sugerido; arquivos de teste alterados
   ```

   O brief nunca carrega `VIBETEST_TOKEN`, `OPENROUTER_API_KEY` ou senhas: o QA lê o que estiver no ambiente do serviço. Critérios de desenho, flaky, BRT e evidência estão em [`QA-PLAYBOOK.md`](QA-PLAYBOOK.md).
4. **Ciclo:** `FAIL` → o coordenador devolve cada falha ao executor dono (escada de escalonamento, degrau 1) com a evidência do QA; corrigida, o QA reexecuta o mesmo caso/auditoria. `PASS` → consolide com a evidência. `BLOQUEADO` (alvo inacessível, credencial ausente) → consulte o usuário.
5. **Ciclo de vida:** a aba `<tN>-qa` é criada pelo coordenador; ao fim da rodada recebe `/new` como os demais e fica zerada para o próximo dispatch. Se não for mais usar, feche apenas a aba que você criou (`herdr tab close <tab_id>`).

**Critério de conclusão:** QA executou o que o brief pedia, reportou PASS/FAIL com evidência reproduzível, falhas voltaram ao executor dono e a aba `<tN>-qa` terminou zerada (ou fechada).

## Envelope Fechado (pesquisa externa)

Use quando houver dúvida de documentação/versão de biblioteca/API/mercado/CVE/trade-off. O coordenador ou o planejador monta e o coordenador envia ao `<tN>-pesq` via `herdr agent prompt <tN>-pesq "<envelope>"`.

Template:

```text
Stack/versões (abstrato): <...>
Restrição técnica: <...>
Pergunta objetiva: <...>
```

**Proibido incluir no envelope:** trechos de código proprietário, nomes internos de cliente/negócio, caminhos locais, `.env`/segredos ou histórico completo da conversa.

**Retorno do pesquisador:** recomendação direta; alternativas com prós/contras; versões/fontes verificadas; riscos/limitações. Se o envelope tiver conteúdo proibido, o pesquisador recusa e pede versão sanitizada. Se a questão exigir trade-off arquitetural crítico ou houver baixa confiança, o pesquisador sinaliza escalar de `MiniMax M3.1 Flash` para `MiniMax-M3#thinking` (pelo painel `<tN>-pesq`, `--role pesq --alt`).

**Critério de conclusão:** recomendação direta com fontes verificadas, alternativas e riscos; pergunta respondida sem contexto do projeto.

## Fan-out / fan-in

0. **Gate de contexto (antes de qualquer dispatch):** rode `herdr-agents --contexts` — painel marcado `!` (≥150K) ou com contexto não relacionado recebe `herdr agent prompt <papel> "/new"` (sem `--wait`, confirme a tela limpa) antes do brief; nunca acumule sobre histórico no limite. Se o nome sumir do `herdr agent list` após o `/new`, enderece o painel pelo `pane_id` nos prompts seguintes.
1. **Fan-out:** `herdr-prompt <papel> <arquivo|->` (sem `--wait`) em paralelo, até 3 executores e o QA sob demanda. Cada handoff leva os 5 campos (ou o brief do QA) e pode lembrar que o controle do `herdr` é exclusivo do painel coordenador. Use arquivo/stdin para preservar crases, `$` e aspas do brief.
2. **Fan-in:** confirme `working`/`blocked` em `herdr agent list` e aguarde as frentes com `herdr-wait --timeout 600000 <papéis...>` (0=settled, 1=timeout, 3=blocked; nada de loop manual com jq/sleep) — o Herdr não notifica sozinho. Inclua `<tN>-qa` quando acionado. Retorne antes só com pedido explícito de acompanhamento em background.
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
5. **Falha estrutural ou redesign:** somente aqui acionar o planejador de novo para replanejar a fatia. Em falha visual/UX persistente, alterne o QA para `--role qa --alt` (`MiMo-V2.6-Pro#medium`) antes de escalar.

## Troca de modelo no mesmo painel e proteção de cota

- **Mesmo painel, sem painel extra:** encerre o agente com `herdr agent prompt <nome> "/exit"`, confirme o prompt do shell via `herdr pane read <pane_id> --source visible` e aguarde o nome sair de `herdr agent list` (evita `agent_name_taken` por alguns segundos); então rode o helper no mesmo painel/nome com o papel/modelo desejado:
  - Pesquisador: `herdr-opencode-worker --pane <id> --name <tN>-pesq --role pesq [--alt]` (`--alt` = `MiniMax-M3#thinking`; principal = `MiniMax M3.1 Flash#high`)
  - Executor 1: `--role exec-1 [--alt]` (alt = `MiMo-V2.6-Flash#low`)
  - Executor 2: `--role exec-2 [--alt]` (alt = `MiMo-V2.6-Pro#medium`, ex.: revisão de segurança)
  - Executor 3: `--role exec-3 [--alt]` (alt = `MiMo-V2.6-Flash#low`, mídia)
  - QA: `--role qa [--alt]` (alt = `MiMo-V2.6-Pro#medium`, análise visual/UX)
  - Coordenador (sessão atual): troque manualmente com `/models` no TUI; recomendação `Muse Ember 1.1#high` (fallback `MiMo-V2.6-Flash#low` em bloqueio regional/mídia).
- **Provedor fora (HTTP 404/`blocked` já na 1ª resposta):** encerre com `/exit`, aguarde o nome sair de `herdr agent list`, suba o helper com `--alt` no mesmo painel/nome e confirme Label·Modelo·variante na tela antes de redespachar; se o `--alt` também falhar, consulte o usuário (cota/indisponibilidade regional) em vez de trocar de CLI por conta própria.
- **Cota:** consulte `opencode api get /api/experimental/usage/limits` (retorna `go.rolling`, `go.weekly`, `go.monthly` com `percent`/`limited`/`resetsAt`, `budgets` e `usageURL`). Referências: janela de 5h = 20% do mensal; semanal = 50% do mensal, reset segunda 00:00 UTC; `opencode.allowance` é campo da API de inferência, não chave de config.
- Nunca use variantes de cota reduzida (sufixo `-fast`) nem modelos MiMo descontinuados; em `MiMo-V2.6` só `low`/`medium`/`high`; em `GLM-5.3-Flash` use `low`/`high`; em `Qwen3.8 Flash` use `low`/`medium`.

## Tarefas cross-repo (skills/outros repos)

- O `cwd` padrão dos painéis é o repositório da sessão. Os perfis `planejador` e `exec-1..3` têm `external_directory` liberado para `/home/marco/projects/esteira-dev/**` e `/home/marco/projects/opencode-skills/**` (leitura no planejador; leitura/escrita nos executores).
- Para tarefas nesses dois repos, despache normalmente com posse exclusiva em paths absolutos; não é preciso editar perfil nem reiniciar painel.
- Para outro repositório fora desses dois: adicione o par `external_directory allow` no perfil (`~/.config/opencode/agents/<papel>.md`, symlink para `skills/orquestrador/agents/`), reinicie o painel (`/exit` → aguarde sair de `herdr agent list` → `herdr-opencode-worker ...`) ou suba a grade com `--cwd` apontando para o repo alvo.
- Atualizações de perfil só valem após reiniciar o painel (perfil carregado no startup do worker).

## Verificação e manutenção

1. Leia cada entrega com `herdr agent read <papel> --source recent-unwrapped --lines 120` (fallback em arquivo temporário, conforme `herdr/SKILL.md`, se vier cortada). Para visão compacta dos painéis use `herdr-agents` (ou `herdr-agents --all`).
2. Valide as alterações de código (`git status`, `git diff` ou testes) antes de consolidar ao usuário.
3. **`/new` de fim de rodada:** para cada agente usado na rodada (planejador, pesquisador, executores e QA `<tN>-qa`), envie `herdr agent prompt <papel> "/new"` (sem `--wait`) e confirme a tela limpa via `--source visible`. Os painéis ficam abertos e zerados — se o nome sumir da listagem após o `/new`, siga endereçando o painel pelo `pane_id`.
4. Worktrees temporários (quando usados em iteração futura) só podem ser removidos após merge e quando nenhum painel aberto operar dentro deles; caso contrário, informe o caminho remanescente.

**Critério de conclusão:** entregas validadas e consolidadas, com planejador, pesquisador e 3 executores abertos e zerados via `/new`; QA usado na rodada também zerado (`<tN>-qa`).
