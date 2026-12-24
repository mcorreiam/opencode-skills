---
name: orquestrador
description: Prepara no Herdr 6 painéis fixos (coordenador atual, planejador, pesquisador isolado e 3 executores) usando modelos OpenCode Go validados; QA sobe sob demanda; adaptação Gemini com invoke_subagent e ask_question.
disable-model-invocation: true
---

# Orquestrador Principal (Herdr) — variante Gemini

Você opera no **painel coordenador** (`$HERDR_PANE_ID`) em **escopo local** (`$HERDR_WORKSPACE_ID` / `$HERDR_TAB_ID`). Use `invoke_subagent` apenas quando painéis Herdr estiverem indisponíveis ou quando pedido. Para divergência/confirmação com o usuário, use `ask_question` quando disponível.

## Objetivo e limite da skill

- **Objetivo:** deixar a grade de **6 papéis fixos** pronta para delegar. Nada além disso.
- **Limite:** ao concluir o Passo 2, encerre com a tabela do estado. NÃO pergunte a próxima tarefa, NÃO sugira tarefa, NÃO inicie fan-out.
- **Prontidão é o fim:** planejamento, delegação, protocolos e manutenção estão na referência canônica [`../../skills/orquestrador/DELEGACAO.md`](../../skills/orquestrador/DELEGACAO.md) (leia antes de delegar em outra conversa).

## Papéis fixos e modelos

| Papel | Nome Herdr | Perfil OpenCode | Principal | Secundário | cwd |
|---|---|---|---|---|---|
| Coordenador | `$HERDR_PANE_ID` (sessão atual) | `orquestrador` | recomendação `opencode-go/muse-ember-1.1#high` | `opencode-go/mimo-v2.6-flash#low` | repo |
| Planejador | `<tN>-plan` | `planejador` | `opencode-go/kimi-k3.2-flash#max` | `opencode-go/kimi-k3.1-pro#max` (fallback/escalonamento) | repo |
| Pesquisador | `<tN>-pesq` | `pesquisador` (isolado) | `opencode-go/mimo-v2.6-pro#medium` | `opencode-go/minimax-m4#high` | `~/agentes/pesquisador` |
| Executor 1 | `<tN>-exec-1` | `exec-1` | `opencode-go/deepseek-v4.1-flash#high` | `opencode-go/mimo-v2.6-flash#low` | repo |
| Executor 2 | `<tN>-exec-2` | `exec-2` | `opencode-go/glm-5.3-flash#high` | `opencode-go/mimo-v2.6-pro#medium` (segurança) | repo |
| Executor 3 | `<tN>-exec-3` | `exec-3` | `opencode-go/qwen3.8-flash#medium` | `opencode-go/mimo-v2.6-flash#low` (mídia) | repo |
| QA (sob demanda) | `<tN>-qa` | `qa` | `opencode-go/deepseek-v4.1-flash#high` | `opencode-go/mimo-v2.6-pro#medium` (visual/UX) | repo |

- O **coordenador** é a sessão atual: não crie 7º painel nem tente fixar o modelo dela por esta skill.
- **QA sob demanda:** fica fora da grade fixa e só sobe numa aba própria (`herdr tab create` + `herdr-opencode-worker --role qa`) quando há entrega para validar; testa/escreve testes, nunca código de produto; protocolo canônico na seção “QA sob demanda” de `DELEGACAO.md`.
- **Pesquisador** roda em `~/agentes/pesquisador` com config isolada (`XDG_CONFIG_HOME=~/agentes/pesquisador/.config`, `OPENCODE_DISABLE_PROJECT_CONFIG=1`, `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1`, `opencode --standalone`, `instructions: []`), sem acesso ao repo.
- **Proibido:** modelos MiMo descontinuados, variantes de cota reduzida (`-fast`), `max`/`minimal`/`xhigh` em MiMo-V2.6; GLM sem `medium`; Qwen sem `high`.

**Divergência:** estado observado fora do alvo (agente/modelo/variante errado, `agent_not_ready`, tela inesperada, `ocupado:<bin>` a fechar, painel `opencode` com trabalho em andamento a converter) → leia `herdr agent get <papel>` e `herdr agent read <papel> --source visible --lines 40`, relate e consulte com `ask_question` antes de agir. O estado observado na tela manda sobre exit code de comando.

A skill `herdr` é a fonte da verdade para sintaxe dos comandos `herdr`.

## Passo 0 — Pré-requisitos

Não instale nada sozinho; se faltar, informe e pare.

1. Dentro do Herdr: `test "${HERDR_ENV:-}" = 1`; `herdr` no `PATH`.
2. Skill `herdr` instalada (por exemplo `~/.gemini/config/skills/herdr/SKILL.md`).
3. `opencode` no `PATH` e os modelos do mapa presentes no catálogo: `opencode models` deve conter `opencode-go/kimi-k3.2-flash`, `opencode-go/kimi-k3.1-pro`, `opencode-go/mimo-v2.6-pro`, `opencode-go/minimax-m4`, `opencode-go/deepseek-v4.1-flash`, `opencode-go/glm-5.3-flash`, `opencode-go/qwen3.8-flash` e `opencode-go/mimo-v2.6-flash`.
4. Perfis globais em `~/.config/opencode/agents/` (`orquestrador`, `planejador`, `exec-1`, `exec-2`, `exec-3`, `qa`), skills `vibetest` e `vibetest-server` em `~/.config/opencode/skills/`, config isolada + agente `pesquisador` em `~/agentes/pesquisador/.config/opencode/`, e override de `capabilities.reasoning.effort = ["low","medium","high"]` para `mimo-v2.6-pro`/`mimo-v2.6-flash` na config global e na isolada.
5. Se o helper `herdr-opencode-worker` estiver disponível no PATH, prefira-o para subir os painéis (ele resolve papel/modelo/variante, isola o pesquisador e cicla variante na TUI). Esta variante documenta o caminho sem helper.

**Critério de conclusão:** pré-requisitos confirmados, ou o que faltou relatado e a skill encerrada.

## Passo 1 — Diagnóstico (somente leitura)

Inspecione a aba atual:

```bash
herdr pane list --workspace "$HERDR_WORKSPACE_ID"
herdr pane layout --pane "$HERDR_PANE_ID"
herdr agent list
command -v opencode
```

Para cada painel de `$HERDR_TAB_ID`, leia `herdr pane process-info --pane <id>` e o `herdr agent list` e classifique em 1 token: `coordenador` | `planejador` (`*-plan`) | `pesquisador` (`*-pesq`) | `executor` (`*-exec-*` ou outro `opencode`) | `qa` (`*-qa`) | `shell livre` | `ocupado:<bin>`.

Exiba tabela compacta (`<=80` cols):

```
| pane | cwd (~24 chars, …) | estado | uso |
opencode: <disponível|ausente> | executores: <N>/3 | planejador: <ok|ausente> | pesquisador: <ok|ausente> | sandbox: <ok|ausente> | qa: <ok (sob demanda)|ativo>
```

**Critério de conclusão:** tabela com todos os painéis de `$HERDR_TAB_ID`, disponibilidade do `opencode`, lacunas de executores (3), planejador, pesquisador e sandbox.

## Passo 2 — Conciliação e Prontidão

**Alvo:** coluna esquerda (`40%`) com coordenador em cima e planejador abaixo; grade 2x2 à direita (`60%`) com `exec-1` (sup. esq.), `exec-2` (sup. dir.), `exec-3` (inf. esq.) e `pesq` (inf. dir.).

1. **Conciliar painéis:**
   - Preserve `$HERDR_PANE_ID`; reaproveite painéis na área direita.
   - Feche `shell livre` excedentes que quebrem a grade; `ocupado:<bin>` ou `opencode` em trabalho → `ask_question` antes.
   - Crie faltantes com `--no-focus` e `--cwd "$PWD"` (`--ratio` proporcional ao painel existente):
     1. `herdr pane split --pane "$HERDR_PANE_ID" --direction right --ratio 0.4 --cwd "$PWD" --no-focus` → `p1`
     2. `herdr pane split --pane "$p1" --direction right --ratio 0.5 --cwd "$PWD" --no-focus` → `p2`
     3. `herdr pane split --pane "$p1" --direction down --ratio 0.5 --cwd "$PWD" --no-focus` → `p3`
     4. `herdr pane split --pane "$p2" --direction down --ratio 0.5 --cwd "$PWD" --no-focus` → `p4`
   - Com painéis parciais, ancore os splits neles para completar os 4 quadrantes (`p1=exec-1`, `p2=exec-2`, `p3=exec-3`, `p4=pesq`).

2. **Nomes:** `<tN>` = sufixo de `$HERDR_TAB_ID` após `:`, em minúsculas (`wC:tC` → `tc`); nomes `<tN>-exec-1`, `<tN>-exec-2`, `<tN>-exec-3`, `<tN>-pesq`, `<tN>-plan`.

3. **Subir os painéis (sem helper):**
   - Em cada painel `shell livre`, exporte o ambiente no shell do painel via `herdr pane run <pane> "..."`:
     - Repo (`plan`, `exec-1..3`): `cd "$PWD"`; `export XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}" OPENCODE_CONFIG_CONTENT='<json>'` com `{"model":"<modelo-base>","default_agent":"<perfil>","agents":{"<perfil>":{"model":"<modelo>#<variante>"}}}`.
     - Pesquisador: `cd "$HOME/agentes/pesquisador"`; `export XDG_CONFIG_HOME="$HOME/agentes/pesquisador/.config" OPENCODE_DISABLE_PROJECT_CONFIG=1 OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1 OPENCODE_CONFIG_CONTENT='{"model":"<modelo-base>","default_agent":"pesquisador","agents":{"pesquisador":{"model":"<modelo>#<variante>"}}}'`.
   - Inicie: `herdr agent start <nome> --kind opencode --pane <pane> -- --standalone`.
   - Aguarde `idle` (`herdr agent wait <nome> --timeout 60000`) e leia `herdr agent read <nome> --source visible --lines 40` até aparecer `<Label> · <Modelo exibido> · <variante>` (`Label` = `Exec-1..3`/`Planejador`/`Pesquisador`). Se a variante não for a alvo, envie `ctrl+t` via `herdr agent send-keys <nome> ctrl+t` até a linha mostrar `· <variante>` (máx. 12 ciclos).
   - Painel `opencode` pré-existente só é reaproveitado se a tela mostrar o label/modelo/variante do papel; caso contrário, `/exit` via `herdr agent prompt <nome> "/exit"`, confirme o prompt do shell por `herdr pane read <pane> --source visible`, **aguarde o nome sair de `herdr agent list`** (evita `agent_name_taken`) e suba com o papel correto no mesmo painel/nome. Trabalho em andamento → `ask_question`.
   - Painel reaproveitado com contexto anterior não relacionado: `herdr agent prompt <nome> "/new"` (sem `--wait`) e confirme a tela limpa.

4. **Planejador (por último):** com o 2x2 pronto, divida o coordenador para baixo:
   `herdr pane split --pane "$HERDR_PANE_ID" --direction down --ratio 0.5 --cwd "$PWD" --no-focus` → `pplan` e inicie `<tN>-plan` como acima.

5. **Encerrar:** emita a tabela final (`executores: 3/3`, `planejador: ok`, `pesquisador: ok`, `sandbox: ok`, modelos/variantes confirmados) e encerre sem perguntar próxima tarefa.

**Critério de conclusão:** grade 2x2 (3 executores + pesquisador) e planejador abaixo do coordenador, todos em `idle`/`done` com perfil/modelo/variante confirmados; skill encerrada.

## Protocolos e operação (referência)

- **Handoff de 5 campos** (Objetivo; Arquivos permitidos com posse exclusiva; Critério de aceite exato; O que NÃO mexer; Retorno esperado com status/arquivos/diff/saída) — template completo em `DELEGACAO.md`.
- **QA sob demanda:** brief próprio em `DELEGACAO.md`; sobe em aba própria, testa com testes do projeto + `vibetest` + `vibetest-server`, só cria/edita testes, e falha reproduzida volta ao executor dono.
- **Envelope Fechado** (Stack/versões abstratas + restrição técnica + pergunta objetiva; proibido código proprietário, nomes de cliente/negócio, caminhos locais, segredos ou histórico completo).
- **Escada de escalonamento:** executor corrige pelo log (inclui falha reproduzida pelo QA) → troca lateral de família → revisão de segurança com `MiMo-V2.6-Pro` no `exec-2` → pesquisa externa com o pesquisador (`MiniMax M4` só em decisão crítica) → planejador só em falha estrutural/redesign.
- **Troca de modelo no mesmo painel:** `/exit`, confirme o prompt do shell e reinicie com o mesmo nome/painel usando o modelo secundário do papel (`pesq`: `MiniMax M4#high`; `exec-1`: `MiMo-V2.6-Flash#low`; `exec-2`: `MiMo-V2.6-Pro#medium`; `exec-3`: `MiMo-V2.6-Flash#low`; `qa`: `MiMo-V2.6-Pro#medium`). Coordenador troca manualmente via `/models`.
- **Cota:** `opencode api get /api/experimental/usage/limits` (rolling 5h = 20% do mensal; weekly = 50%, reset segunda 00:00 UTC).
- **Manutenção:** ao fim da rodada, `/new` em planejador, pesquisador, executores e QA usados, confirmando a tela limpa; painéis permanecem abertos.
- **Limitação conhecida:** esta variante foi atualizada junto com a skill principal, mas o runtime Gemini não foi validado ao vivo nesta máquina; se o harness não suportar `herdr pane run`/`OPENCODE_CONFIG_CONTENT`, use o helper `herdr-opencode-worker` (se disponível) ou valide os comandos antes de operar.
