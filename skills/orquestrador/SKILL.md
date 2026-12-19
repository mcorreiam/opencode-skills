---
name: orquestrador
description: Prepara no Herdr a grade 2x2 de executores e o painel do planejador; encerra na prontidão, sem executar tarefa.
disable-model-invocation: true
---

# Orquestrador Principal (Herdr)

Você opera no **painel coordenador** (`$HERDR_PANE_ID`) da aba `$HERDR_TAB_ID`. Use `subagent` só quando painéis Herdr estiverem indisponíveis ou quando pedido.

**Alvos:** 4 executores `opencode` no padrão do helper `herdr-opencode-worker`; 1 planejador em `opencode-go/kimi-k3.1-pro`, variante `high`, no painel abaixo do coordenador.

**Prontidão é o fim da skill:** ao concluir o Passo 2, encerre com a tabela de estado; a próxima tarefa e a delegação ficam para outra conversa. Para planejar e delegar, leia [`DELEGACAO.md`](DELEGACAO.md).

**Por quê:** escrever o brief e delegar são duas verificações da mesma tarefa — uma pelo orquestrador, outra pelo executor; o preparo existe para que isso aconteça com a grade já pronta.

**Divergência** (estado observado fora do alvo em `agent get`/`Build ·`: modelo ou variante que não batem, `agent_not_ready`, tela inesperada, painel `ocupado:<bin>` que precise ser fechado): leia `herdr agent get <papel>` e `herdr agent read <papel> --source visible --lines 40`, relate o que viu e consulte o usuário (`question` quando disponível) antes de agir. Exceção: o estado observado manda sobre o exit code do helper — se o helper falhou mas a tela confirma modelo e variante e o agente está `idle`, releia a tela uma vez e siga.

A skill `herdr` é a fonte da verdade para sintaxe e semântica dos comandos `herdr` citados aqui.

## Passo 0 — Pré-requisitos

1. **Dentro do Herdr:** `test "${HERDR_ENV:-}" = 1`.
2. **Binário `herdr` no `PATH`:** `command -v herdr`. Ausente → informe que é preciso instalar o Herdr CLI e abrir a sessão dentro do Herdr.
3. **Skill `herdr` instalada:** `~/.config/opencode/skills/herdr/SKILL.md` ou `~/.gemini/config/skills/herdr/SKILL.md`.
4. **Helper e modelo dos executores:**
   ```bash
   command -v herdr-opencode-worker
   read -r ALVO_MODEL ALVO_VARIANT < <(herdr-opencode-worker --defaults)
   opencode models | grep -qx "$ALVO_MODEL"
   ```
5. **Modelo do planejador:** `opencode models | grep -qx opencode-go/kimi-k3.1-pro`.

Item ausente → informe o que falta e encerre; instalar é decisão do usuário. O OpenCode faz fallback silencioso quando o modelo configurado não existe, então o alvo precisa estar no catálogo antes de subir qualquer agente.

**Critério de conclusão:** os 5 itens confirmados, ou o item que faltou relatado e a skill encerrada.

## Passo 1 — Diagnóstico (somente leitura)

Atalho: `orquestrador-doctor` roda os Passos 0 e 1 numa tacada (valida pré-requisitos, incluindo o modelo do planejador, imprime a tabela compacta e `opencode: disponível | grade 2x2: N/4 | planejador: ok|ausente`; sai 1 se algum pré-requisito faltar).

Equivalente manual:

```bash
herdr pane layout --pane "$HERDR_PANE_ID"
herdr pane list --workspace "$HERDR_WORKSPACE_ID" | jq -r --arg t "$HERDR_TAB_ID" '.result.panes[] | select(.tab_id==$t) | [.pane_id, (.agent // "-"), (.agent_status // "-"), .cwd] | @tsv'
herdr agent list | jq -r --arg t "$HERDR_TAB_ID" '.result.agents[] | select(.tab_id==$t) | [(.name // "-"), .pane_id, .agent, .agent_status, .cwd] | @tsv'
command -v opencode
```

Classifique cada painel de `$HERDR_TAB_ID` em 1 token, lendo `herdr pane process-info --pane <id>`: `coordenador` | `planejador` (agente com nome terminado em `-plan`) | `shell livre` | `ocupado:<bin>`.

Exiba tabela compacta (`<=80` cols):

```
| pane | tab | cwd (~24 chars, …) | estado | uso |
opencode: <disponível|ausente> | grade 2x2: <N>/4 | planejador: <ok|ausente>
```

`opencode` ausente → encerre aqui.

**Critério de conclusão:** tabela com todos os painéis de `$HERDR_TAB_ID`, disponibilidade do `opencode`, lacunas da **grade 2x2** e estado do **planejador**.

## Passo 2 — Conciliação e Prontidão

**Alvo:** coluna esquerda com o **coordenador** (`40%`) e o **planejador** abaixo; **grade 2x2** à direita (`60%`).

1. **Conciliar painéis:**
   - Preserve `$HERDR_PANE_ID` e reaproveite painéis `opencode` ou `shell livre` já posicionados na área direita.
   - Feche painéis `shell livre` que ultrapassem os 4 executores ou quebrem a grade.
   - Crie os painéis faltantes com `--no-focus` e `--cwd "$PWD"`:
     1. `herdr pane split --pane "$HERDR_PANE_ID" --direction right --ratio 0.4 --cwd "$PWD" --no-focus` → `p1` (área direita)
     2. `herdr pane split --pane "$p1" --direction right --ratio 0.5 --cwd "$PWD" --no-focus` → `p2` (sup. direito)
     3. `herdr pane split --pane "$p1" --direction down --ratio 0.5 --cwd "$PWD" --no-focus` → `p3` (inf. esquerdo)
     4. `herdr pane split --pane "$p2" --direction down --ratio 0.5 --cwd "$PWD" --no-focus` → `p4` (inf. direito)
   - Com painéis parciais na direita, ancore os splits neles para completar os 4 quadrantes.

2. **Subir os 4 executores:**
   - Nomes únicos: use o id da aba como prefixo — `<tN>-1`…`<tN>-4`, onde `<tN>` é o sufixo de `$HERDR_TAB_ID` (ex.: aba `wC:t6` → `t6-1`…`t6-4`). É único por construção entre abas e válido em `[a-z][a-z0-9_-]{0,31}`; se o nome ainda estiver vivo, acrescente sufixo numérico até achar livre.
   - Em cada quadrante em `shell livre`: `herdr-opencode-worker --pane <id> --name <papel>`.
   - O helper sobe o agente e confirma `Build · <modelo> · <variante>` (detalhes em `herdr-opencode-worker --help`); use o helper porque o `opencode` interativo não fixa modelo/variante.
   - Os 4 helpers retornaram `ok` → siga; falha do helper → verifique o estado observado conforme **Divergência**.

3. **Reutilizados:** para cada `opencode` pré-existente, leia `--source visible` e a linha `Build ·`:
   - **Modelo e variante no alvo** → com contexto de trabalho anterior não relacionado, envie `herdr agent prompt <papel> "/new"` (sem `--wait`) e confirme a tela limpa. Preserve o contexto só quando a frente continuar o trabalho aberto ali.
   - **Fora do alvo** → `/new` limpa a conversa e mantém o modelo do processo. Encerre o agente do painel (`herdr agent prompt <papel> "/exit"`) e confirme via `herdr pane read <id> --source visible` que o painel voltou ao prompt do shell; então suba com o helper, reutilizando o mesmo nome. `herdr agent list` pode seguir mostrando o agente encerrado: o sinal confiável é o prompt do shell na tela. Painel com trabalho em andamento → **divergência**.

4. **Planejador (por último):** com o 2x2 pronto, divida o coordenador para baixo — dividir antes quebra a geometria.
   ```bash
   herdr pane split --pane "$HERDR_PANE_ID" --direction down --ratio 0.5 --cwd "$PWD" --no-focus   # → pplan
   herdr-opencode-worker --pane <pplan> --name <tN>-plan --model opencode-go/kimi-k3.1-pro --variant high --display Kimi
   ```
   `--display Kimi` faz o helper falhar em vez de aceitar fallback de modelo. Nome único e reutilização como no item 3. Variante `high` não confirmada na linha `Build ·` → **divergência**.

5. **Encerrar:** emita a tabela do estado final (`grade 2x2: 4/4`, `planejador: ok`, modelos/variantes confirmados) e encerre a skill.

**Critério de conclusão:** grade 2x2 `4/4` em `idle`/`done` no modelo e variante alvo, planejador em `idle`/`done` em `opencode-go/kimi-k3.1-pro` `high`, tabela final emitida.
