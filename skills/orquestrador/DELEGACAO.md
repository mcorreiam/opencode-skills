# Delegação (referência do orquestrador)

Leitura para a conversa que planeja e delega. A prontidão da grade é feita pela skill `orquestrador`; aqui está o que vem depois.

## Papéis e especialização

- **Coordenador (`orquestrador`)**: despacha, cobra critérios, aplica a escada de escalonamento e consolida. Não edita código de produto; não navega na web.
- **Planejador (`<tN>-plan`, `planejador`)**: só para feature nova, decisão arquitetural ou falha estrutural/redesign. Lê o repo e escreve apenas specs/docs (`docs/`, `.scratch/`); nunca implementa código de produto.
- **Pesquisador (`<tN>-pesq`, `pesquisador`)**: isolado em `~/agentes/pesquisador`, sem acesso ao repo e sem shell; só web + próprio sandbox. Responde apenas Envelope Fechado.
- **Executores (`<tN>-exec-1..3`)**: `exec-1` back-end/rotas/APIs/CLI/scripts/integrações/geral; `exec-2` lógica pesada/refatoração/debugging difícil/testes complexos/segurança; `exec-3` front-end/componentes/UI/CSS/responsividade/acessibilidade/mídia. Especialização é afinidade, não trava rígida: o coordenador pode redistribuir testes/docs/mocks se houver desequilíbrio.

## Planejamento

1. **Gate:** use o planejador quando a tarefa pedir **≥2 frentes independentes**, feature nova, decisão arquitetural ou travamento estrutural; com uma frente só, delegue direto a um executor.
2. **Prompt:** `herdr agent prompt <tN>-plan "<brief>"` (sem `--wait`) com objetivo, contexto do repo e restrições. O planejador opera em leitura (exceto specs/docs) e devolve fatias verticais pequenas.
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

## Envelope Fechado (pesquisa externa)

Use quando houver dúvida de documentação/versão de biblioteca/API/mercado/CVE/trade-off. O coordenador ou o planejador monta e o coordenador envia ao `<tN>-pesq` via `herdr agent prompt <tN>-pesq "<envelope>"`.

Template:

```text
Stack/versões (abstrato): <...>
Restrição técnica: <...>
Pergunta objetiva: <...>
```

**Proibido incluir no envelope:** trechos de código proprietário, nomes internos de cliente/negócio, caminhos locais, `.env`/segredos ou histórico completo da conversa.

**Retorno do pesquisador:** recomendação direta; alternativas com prós/contras; versões/fontes verificadas; riscos/limitações. Se o envelope tiver conteúdo proibido, o pesquisador recusa e pede versão sanitizada. Se a questão exigir trade-off arquitetural crítico ou houver baixa confiança, o pesquisador sinaliza escalar de `MiMo-V2.6-Pro` para `MiniMax M4` (pelo painel `<tN>-pesq`, `--role pesq --alt`).

**Critério de conclusão:** recomendação direta com fontes verificadas, alternativas e riscos; pergunta respondida sem contexto do projeto.

## Fan-out / fan-in

1. **Fan-out:** `herdr agent prompt <papel> "<handoff>"` (sem `--wait`) em paralelo, até 3 executores. Cada handoff leva os 5 campos e pode lembrar que o controle do `herdr` é exclusivo do painel coordenador.
2. **Fan-in:** confirme `working`/`blocked` em `herdr agent list` e aguarde **cada** frente com `herdr agent wait <papel> --timeout 180000` — o Herdr não notifica sozinho. Retorne antes só com pedido explícito de acompanhamento em background.
   - `blocked`: leia `--source visible` e consulte o usuário antes de responder o diálogo.
   - `agent_prompt_stalled`, `timeout` ou `unknown`: leia `herdr agent get <papel>` e `--source visible`; reenvie no máximo 1 vez, e só com confirmação de que o prompt não entrou.
   - Falha ou rate-limit: consulte o usuário antes de trocar CLI ou modelo.
   - Contexto do worker perto do fim da janela: `herdr agent prompt <papel> "/new"` e reenvie o handoff da frente, em vez de seguir acumulando.

**Critério de conclusão:** todas as frentes em `idle`/`done` com entrega reportada.

## Escada de Escalonamento

Aplique sempre o degrau mais barato capaz de resolver:

1. **Erro 1:** o próprio executor corrige usando o log do teste/build.
2. **Erro 2:** troca lateral para outro executor de família diferente (ex.: `DeepSeek` ↔ `GLM`, ou revisão rápida com `MiMo-V2.6-Flash`), dentro do mesmo escopo autorizado.
3. **Revisão de segurança:** em auth, permissões, pagamentos, webhooks, parsing de entrada externa e sanitização/injeção, rodar revisão com `MiMo-V2.6-Pro` no painel `<tN>-exec-2` antes do merge (troca de modelo do painel conforme seção abaixo).
4. **Dúvida externa:** enviar Envelope Fechado ao pesquisador (`MiMo-V2.6-Pro` primeiro; `MiniMax M4` só em decisão crítica ou baixa confiança).
5. **Falha estrutural ou redesign:** somente aqui acionar o planejador de novo para replanejar a fatia.

## Troca de modelo no mesmo painel e proteção de cota

- **Mesmo painel, sem painel extra:** encerre o agente com `herdr agent prompt <nome> "/exit"`, confirme o prompt do shell via `herdr pane read <pane_id> --source visible` e aguarde o nome sair de `herdr agent list` (evita `agent_name_taken` por alguns segundos); então rode o helper no mesmo painel/nome com o papel/modelo desejado:
  - Pesquisador: `herdr-opencode-worker --pane <id> --name <tN>-pesq --role pesq [--alt]` (`--alt` = `MiniMax M4#high`)
  - Executor 1: `--role exec-1 [--alt]` (alt = `MiMo-V2.6-Flash#low`)
  - Executor 2: `--role exec-2 [--alt]` (alt = `MiMo-V2.6-Pro#medium`, ex.: revisão de segurança)
  - Executor 3: `--role exec-3 [--alt]` (alt = `MiMo-V2.6-Flash#low`, mídia)
  - Coordenador (sessão atual): troque manualmente com `/models` no TUI; recomendação `Muse Ember 1.1` (fallback `MiMo-V2.6-Flash` em bloqueio regional/mídia).
- **Cota:** consulte `opencode api get /api/experimental/usage/limits` (retorna `go.rolling`, `go.weekly`, `go.monthly` com `percent`/`limited`/`resetsAt`, `budgets` e `usageURL`). Referências: janela de 5h = 20% do mensal; semanal = 50% do mensal, reset segunda 00:00 UTC; `opencode.allowance` é campo da API de inferência, não chave de config.
- Nunca use variantes de cota reduzida (sufixo `-fast`) nem modelos MiMo descontinuados; em `MiMo-V2.6` só `low`/`medium`/`high`; em `GLM-5.3-Flash` use `low`/`high`; em `Qwen3.8 Flash` use `low`/`medium`.

## Verificação e manutenção

1. Leia cada entrega com `herdr agent read <papel> --source recent-unwrapped --lines 120` (fallback em arquivo temporário, conforme `herdr/SKILL.md`, se vier cortada).
2. Valide as alterações de código (`git status`, `git diff` ou testes) antes de consolidar ao usuário.
3. **`/new` de fim de rodada:** para cada agente usado na rodada (planejador, pesquisador e executores), envie `herdr agent prompt <papel> "/new"` (sem `--wait`) e confirme a tela limpa via `--source visible`. Os painéis ficam abertos e zerados.
4. Worktrees temporários (quando usados em iteração futura) só podem ser removidos após merge e quando nenhum painel aberto operar dentro deles; caso contrário, informe o caminho remanescente.

**Critério de conclusão:** entregas validadas e consolidadas, com planejador, pesquisador e 3 executores abertos e zerados via `/new`.
