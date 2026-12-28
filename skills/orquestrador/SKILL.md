---
name: orquestrador
description: Prepara no Herdr 6 painéis fixos — coordenador (sessão atual), planejador, pesquisador isolado e 3 executores especializados — e encerra na prontidão, sem executar tarefa; QA sobe sob demanda ao testar.
disable-model-invocation: true
---

# Orquestrador Principal (Herdr)

Você opera no **painel coordenador** (`$HERDR_PANE_ID`) da aba `$HERDR_TAB_ID`. Use `subagent` só quando painéis Herdr estiverem indisponíveis ou quando pedido.

**Alvos (6 papéis fixos + QA sob demanda):**

| Papel | Painel / nome | Perfil OpenCode | Modelo principal | Secundário / troca | cwd |
|---|---|---|---|---|---|
| Coordenador | `$HERDR_PANE_ID` (sessão atual) | `orquestrador` | recomendação `opencode-go/muse-ember-1.1#high` | `opencode-go/mimo-v2.6-flash#low` se bloqueio/mídia | repo |
| Planejador | `<tN>-plan` | `planejador` | `opencode-go/kimi-k3.2-flash#max` | `opencode-go/kimi-k3.1-pro#max` (fallback/escalonamento) | repo |
| Pesquisador | `<tN>-pesq` | `pesquisador` (isolado) | `opencode-go/minimax-m3.1-flash#high` | `opencode-go/minimax-m3#thinking` | `~/agentes/pesquisador` |
| Executor 1 | `<tN>-exec-1` | `exec-1` | `opencode-go/deepseek-v4.1-flash#high` | `opencode-go/mimo-v2.6-flash#low` | repo |
| Executor 2 | `<tN>-exec-2` | `exec-2` | `openrouter/deepseek/deepseek-v4.1-flash-1214#high` | `opencode-go/mimo-v2.6-pro#medium` (segurança) | repo |
| Executor 3 | `<tN>-exec-3` | `exec-3` | `opencode-go/qwen3.8-flash#medium` | `opencode-go/mimo-v2.6-flash#low` (mídia) | repo |
| QA (sob demanda) | `<tN>-qa` | `qa` | `opencode-go/deepseek-v4.1-flash#high` | `opencode-go/mimo-v2.6-pro#medium` (visual/UX) | repo |

- **Coordenação:** a sessão atual é o coordenador; a skill não cria um 7º painel nem altera o modelo dela.
- **Fonte dos defaults:** `herdr-opencode-worker --defaults --role <papel>` define modelo/variante de cada worker; o `orquestrador-doctor` confere o alinhamento com os perfis dos agentes. A tabela acima é referência humana.
- **Modelos do Planejador:** principal `opencode-go/kimi-k3.2-flash#max` (variante `#max` explícita — não deixar cair em `#high`); fallback de escalonamento `opencode-go/kimi-k3.1-pro#max` para decisões arquiteturais/redesign ou quando a primeira spec falhar (`herdr-opencode-worker --role plan --alt`). Decisão de 2026-12-24 apoiada no piloto + cota 9× maior; ampliar o mini-benchmark continua recomendado, e trocas futuras exigem ranking + mini-benchmark interno (`~/.config/opencode/skills/ranking-planejador/MINI-BENCHMARK.md`) registrados.
- **QA sob demanda:** fica fora da grade fixa e não sobe na prontidão. Quando houver entrega para validar, o coordenador cria `<tN>-qa` numa aba própria (ou reaproveita um `*-qa` vivo) via `herdr-opencode-worker --role qa`; protocolo completo em [`DELEGACAO.md`](DELEGACAO.md), seção “QA sob demanda”.
- **Pesquisador:** `--role pesq` no helper já isola config (`XDG_CONFIG_HOME` próprio), roda `opencode --standalone`, desativa config de projeto/CLAUDE e entra em `~/agentes/pesquisador` (sem `.git`, sem symlink, sem acesso ao repo).
- **MCP por papel nos workers (só workers iniciados/reiniciados):** `herdr-opencode-worker` injeta `mcp.<nome>.enabled=false` em `OPENCODE_CONFIG_CONTENT` para não subir os 12 MCPs globais em cada `opencode --standalone` (`plan`: nenhum MCP; `exec-1..3`: só `context7`; `qa`: `context7` + `playwright`). Mockups no `exec-3` usam `stitch_mockup.py` via shell, não MCP `stitch`/`paper`.
- **Prontidão é o fim da skill:** ao concluir o Passo 2, encerre com a tabela de estado. Quando uma nova tarefa chegar nesta aba/conversa, carregue [`DELEGACAO.md`](DELEGACAO.md) e siga o gate de entrada dele; `DELEGACAO.md` é a fonte da verdade para planejar, delegar, validar e trocar modelos.
- **Por quê:** escrever o brief e delegar são duas verificações da mesma tarefa — uma pelo orquestrador, outra pelo executor; o preparo existe para que isso aconteça com a grade já pronta.

**Divergência** (estado observado fora do alvo em `agent get`/`Build ·`: agente/modelo/variante que não batem, `agent_not_ready`, tela inesperada, painel `ocupado:<bin>` que precise ser fechado, painel `opencode` com trabalho em andamento que será convertido): leia `herdr agent get <papel>` e `herdr agent read <papel> --source visible --lines 40`, relate o que viu e consulte o usuário (`question` quando disponível) antes de agir. Exceção: o estado observado manda sobre o exit code do helper — se o helper falhou mas a tela confirma perfil/modelo/variante e o agente está `idle`, releia a tela uma vez e siga.

**Antes do primeiro comando `herdr`: carregue a skill `herdr`** — fonte da verdade para sintaxe, retorno JSON e semântica. Em especial, `pane split` retorna o novo painel em `.result.pane.pane_id`.

## Passo 0 — Pré-requisitos

Atalho: rode **`orquestrador-doctor`**. Ele valida os pré-requisitos e, se tudo passar, já imprime o diagnóstico do Passo 1. Saída não zero (`FALHA ...`) → relate as linhas de falha e encerre; instalar/ajustar é decisão do usuário.

Checagens cobertas pelo doctor:
1. Dentro do Herdr (`HERDR_ENV=1`), `herdr` no `PATH`, skill `herdr` instalada (`~/.config/opencode/skills/herdr/SKILL.md` ou `~/.gemini/config/skills/herdr/SKILL.md`), `opencode` e helpers `herdr-opencode-worker`, `herdr-prompt` e `herdr-agents` disponíveis.
2. Os 6 modelos principais e os 5 secundários (`pesq`, `exec-1..3`, `qa`) existem no catálogo via `herdr-opencode-worker --defaults --role ... [--alt]`.
3. Perfis globais `orquestrador`, `planejador`, `exec-1..3`, `qa` instalados em `~/.config/opencode/agents/`.
4. Sandbox `~/agentes/pesquisador` existe, sem `.git`, sem symlink, com config isolada e agente `pesquisador`; override de variantes do MiMo-V2.6 presente na config global e na isolada.
5. Skills `vibetest` e `vibetest-server` instaladas em `~/.config/opencode/skills/` (necessárias ao QA sob demanda).

**Critério de conclusão:** `orquestrador-doctor` saiu 0, ou as `FALHA` foram relatadas e a skill encerrada.

## Passo 1 — Diagnóstico (somente leitura)

Use a tabela impressa pelo `orquestrador-doctor`:

```
pane    cwd    estado    uso    agente
...
opencode: disponível | executores: N/3 | planejador: ok|ausente | pesquisador: ok|ausente | sandbox: ok | qa: ok (sob demanda)|ativo
```

Classificação por painel de `$HERDR_TAB_ID`: `coordenação` (o painel atual), `planejador` (`*-plan`), `pesquisador` (`*-pesq`), `executor` (`*-exec-*` ou outro `opencode`), `qa` (`*-qa`), `livre` (shell livre) ou `ocupado`.

**Critério de conclusão:** tabela com todos os painéis da aba, disponibilidade do `opencode` e lacunas de `executores: N/3`, planejador, pesquisador e sandbox; QA classificado como `sob demanda` (pronto para subir) ou `ativo`.

## Passo 2 — Conciliação e Prontidão

**Alvo:** coluna esquerda (`40%`) com o **coordenador** em cima e o **planejador** abaixo; **grade 2x2** à direita (`60%`) com `exec-1` (sup. esq.), `exec-2` (sup. dir.), `exec-3` (inf. esq.) e `pesq` (inf. dir.).

**Caminho feliz (aba só com o coordenador):** rode **`orquestrador-ready`** — ele cria a grade, sobe os 5 workers e imprime a tabela final. Saída não zero (`DIVERGENCIA ...`: aba não vazia, nome vivo ou falha do helper) → siga os itens 1–3 manuais abaixo. Qualquer **Divergência** continua exigindo o usuário antes de agir.

1. **Conciliar painéis:**
   - Preserve `$HERDR_PANE_ID` e reaproveite painéis na área direita. Um painel faz parte da grade quando está em `shell livre` ou já é `opencode` nos moldes abaixo.
   - Feche painéis `shell livre` excedentes que ultrapassem os 4 quadrantes ou quebrem a grade com `herdr pane close <pane_id>`. Painel `ocupado:<bin>` ou `opencode` com trabalho em andamento que precise sair → **Divergência** (pergunte antes).
   - Crie os painéis faltantes com `--no-focus` e `--cwd "$PWD"`:
     ```bash
     p1=$(herdr pane split --pane "$HERDR_PANE_ID" --direction right --ratio 0.4 --cwd "$PWD" --no-focus | jq -r '.result.pane.pane_id')
     p2=$(herdr pane split --pane "$p1" --direction right --ratio 0.5 --cwd "$PWD" --no-focus | jq -r '.result.pane.pane_id')
     p3=$(herdr pane split --pane "$p1" --direction down --ratio 0.5 --cwd "$PWD" --no-focus | jq -r '.result.pane.pane_id')
     p4=$(herdr pane split --pane "$p2" --direction down --ratio 0.5 --cwd "$PWD" --no-focus | jq -r '.result.pane.pane_id')
     ```
     `p1` = sup. esq. (`exec-1`), `p2` = sup. dir. (`exec-2`), `p3` = inf. esq. (`exec-3`), `p4` = inf. dir. (`pesq`). Se um parse falhar, leia `herdr pane layout` antes de repetir qualquer split — o comando não é idempotente.

2. **Nomes e reutilização:**
   - `<tN>` é o sufixo de `$HERDR_TAB_ID` depois de `:` em minúsculas (`wC:tC` → `tc`; `wC:t6` → `t6`), para respeitar `[a-z][a-z0-9_-]{0,31}`. Nomes: `<tN>-exec-1`, `<tN>-exec-2`, `<tN>-exec-3`, `<tN>-pesq`, `<tN>-plan`. Se o helper retornar `agent_name_taken`, acrescente sufixo numérico e repita.
   - Painel em `shell livre`: suba com `herdr-opencode-worker --pane <id> --name <nome> --role <exec-1|exec-2|exec-3> --cwd "$PWD"`; para o pesquisador use `--role pesq` sem `--cwd` (o helper força a sandbox e rejeita outro diretório).
   - Painel `opencode` pré-existente: só reaproveite como papel se a tela mostrar o agente/label e modelo/variante alvo (`Exec-1..3`/`Planejador`/`Pesquisador`). Nesse caso, se houver contexto anterior não relacionado, envie `herdr agent prompt <nome> "/new"` (sem `--wait`) e confirme a tela limpa.
   - Painel `opencode` fora do alvo (perfil antigo, modelo errado ou sem label de papel): encerre com `herdr agent prompt <nome> "/exit"`, confirme via `herdr pane read <id> --source visible` que voltou ao prompt do shell **e aguarde o nome sair de `herdr agent list`** (o Herdr pode recusar o mesmo nome por alguns segundos com `agent_name_taken`); então suba com o helper no mesmo painel/nome. Se houver trabalho em andamento → **Divergência**.
   - Cheque `herdr agent read <papel> --source visible --lines 40` (texto puro, não JSON — não passe por `jq`): o helper já confirma `Label · Modelo · variante` (e cicla variante via `ctrl+t` até o alvo). Falha do helper → **Divergência**.

3. **Planejador (por último):** com a grade 2x2 pronta, divida o coordenador para baixo — dividir antes quebra a geometria.
   ```bash
   pplan=$(herdr pane split --pane "$HERDR_PANE_ID" --direction down --ratio 0.5 --cwd "$PWD" --no-focus | jq -r '.result.pane.pane_id')
   herdr-opencode-worker --pane "$pplan" --name <tN>-plan --role plan --cwd "$PWD"
   ```
   Reutilização/conversão como no item 2.

4. **Encerrar:** exiba a tabela do estado final (`executores: 3/3`, `planejador: ok`, `pesquisador: ok`, `sandbox: ok`, `qa: ok (sob demanda)`, modelos/variantes confirmados na tela). O `orquestrador-ready` já imprime a tabela; no fluxo manual, use a linha `ok: nome [pane] — Label · Modelo · variante` de cada worker + `orquestrador-doctor` para o resumo. Encerre a skill sem perguntar próxima tarefa. Se o usuário trouxer uma nova tarefa nesta mesma aba, carregue [`DELEGACAO.md`](DELEGACAO.md) e siga o gate de entrada; entregas a validar seguem a seção “QA sob demanda”.

**Critério de conclusão:** grade 2x2 à direita (`exec-1`, `exec-2`, `exec-3`, `pesq`) + planejador abaixo do coordenador; `executores: 3/3`, `planejador: ok`, `pesquisador: ok`, `sandbox: ok` em `idle`/`done` nos modelos/variantes alvo; QA não sobe na prontidão (capacidade `qa: ok (sob demanda)` confirmada pelo doctor); tabela final emitida.
