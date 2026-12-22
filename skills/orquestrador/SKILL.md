---
name: orquestrador
description: Prepara no Herdr 6 painéis fixos — coordenador (sessão atual), planejador, pesquisador isolado e 3 executores especializados — e encerra na prontidão, sem executar tarefa.
disable-model-invocation: true
---

# Orquestrador Principal (Herdr)

Você opera no **painel coordenador** (`$HERDR_PANE_ID`) da aba `$HERDR_TAB_ID`. Use `subagent` só quando painéis Herdr estiverem indisponíveis ou quando pedido.

**Alvos (6 papéis fixos):**

| Papel | Painel / nome | Perfil OpenCode | Modelo principal | Secundário / troca | cwd |
|---|---|---|---|---|---|
| Coordenador | `$HERDR_PANE_ID` (sessão atual) | `orquestrador` | recomendação `opencode-go/muse-ember-1.1` | `opencode-go/mimo-v2.6-flash#low` se bloqueio/mídia | repo |
| Planejador | `<tN>-plan` | `planejador` | `opencode-go/kimi-k3.1-pro#high` | — | repo |
| Pesquisador | `<tN>-pesq` | `pesquisador` (isolado) | `opencode-go/mimo-v2.6-pro#medium` | `opencode-go/minimax-m4#high` | `~/agentes/pesquisador` |
| Executor 1 | `<tN>-exec-1` | `exec-1` | `opencode-go/deepseek-v4.1-flash#low` | `opencode-go/mimo-v2.6-flash#low` | repo |
| Executor 2 | `<tN>-exec-2` | `exec-2` | `opencode-go/glm-5.3-flash#low` (`#high` só bug difícil) | `opencode-go/mimo-v2.6-pro#medium` (segurança) | repo |
| Executor 3 | `<tN>-exec-3` | `exec-3` | `opencode-go/qwen3.8-flash#low` (`#medium` em layout complexo) | `opencode-go/mimo-v2.6-flash#low` (mídia) | repo |

- **Coordenação:** a sessão atual é o coordenador; a skill não cria um 7º painel nem altera o modelo dela.
- **Pesquisador:** `--role pesq` no helper já isola config (`XDG_CONFIG_HOME` próprio), roda `opencode --standalone`, desativa config de projeto/CLAUDE e entra em `~/agentes/pesquisador` (sem `.git`, sem symlink, sem acesso ao repo).
- **Prontidão é o fim da skill:** ao concluir o Passo 2, encerre com a tabela de estado; a próxima tarefa e a delegação ficam para outra conversa. Para planejar, delegar, trocar modelos e usar protocolos, leia [`DELEGACAO.md`](DELEGACAO.md).
- **Por quê:** escrever o brief e delegar são duas verificações da mesma tarefa — uma pelo orquestrador, outra pelo executor; o preparo existe para que isso aconteça com a grade já pronta.

**Divergência** (estado observado fora do alvo em `agent get`/`Build ·`: agente/modelo/variante que não batem, `agent_not_ready`, tela inesperada, painel `ocupado:<bin>` que precise ser fechado, painel `opencode` com trabalho em andamento que será convertido): leia `herdr agent get <papel>` e `herdr agent read <papel> --source visible --lines 40`, relate o que viu e consulte o usuário (`question` quando disponível) antes de agir. Exceção: o estado observado manda sobre o exit code do helper — se o helper falhou mas a tela confirma perfil/modelo/variante e o agente está `idle`, releia a tela uma vez e siga.

A skill `herdr` é a fonte da verdade para sintaxe e semântica dos comandos `herdr` citados aqui.

## Passo 0 — Pré-requisitos

Atalho: rode **`orquestrador-doctor`**. Ele valida os pré-requisitos e, se tudo passar, já imprime o diagnóstico do Passo 1. Saída não zero (`FALHA ...`) → relate as linhas de falha e encerre; instalar/ajustar é decisão do usuário.

Checagens cobertas pelo doctor:
1. Dentro do Herdr (`HERDR_ENV=1`), `herdr` no `PATH`, skill `herdr` instalada (`~/.config/opencode/skills/herdr/SKILL.md` ou `~/.gemini/config/skills/herdr/SKILL.md`), `opencode` e helper `herdr-opencode-worker` disponíveis.
2. Os 5 modelos principais e os 4 secundários existem no catálogo `opencode-go` (via `herdr-opencode-worker --defaults --role ... [--alt]`).
3. Perfis globais `orquestrador`, `planejador`, `exec-1..3` instalados em `~/.config/opencode/agents/`.
4. Sandbox `~/agentes/pesquisador` existe, sem `.git`, sem symlink, com config isolada e agente `pesquisador`; override de variantes do MiMo-V2.6 presente na config global e na isolada.

**Critério de conclusão:** `orquestrador-doctor` saiu 0, ou as `FALHA` foram relatadas e a skill encerrada.

## Passo 1 — Diagnóstico (somente leitura)

Use a tabela impressa pelo `orquestrador-doctor`:

```
pane    cwd    estado    uso    agente
...
opencode: disponível | executores: N/3 | planejador: ok|ausente | pesquisador: ok|ausente | sandbox: ok
```

Classificação por painel de `$HERDR_TAB_ID`: `coordenação` (o painel atual), `planejador` (`*-plan`), `pesquisador` (`*-pesq`), `executor` (`*-exec-*` ou outro `opencode`), `livre` (shell livre) ou `ocupado`.

**Critério de conclusão:** tabela com todos os painéis da aba, disponibilidade do `opencode` e lacunas de `executores: N/3`, planejador, pesquisador e sandbox.

## Passo 2 — Conciliação e Prontidão

**Alvo:** coluna esquerda (`40%`) com o **coordenador** em cima e o **planejador** abaixo; **grade 2x2** à direita (`60%`) com `exec-1` (sup. esq.), `exec-2` (sup. dir.), `exec-3` (inf. esq.) e `pesq` (inf. dir.).

1. **Conciliar painéis:**
   - Preserve `$HERDR_PANE_ID` e reaproveite painéis na área direita. Um painel faz parte da grade quando está em `shell livre` ou já é `opencode` no moldes abaixo.
   - Feche painéis `shell livre` excedentes que ultrapassem os 4 quadrantes ou quebrem a grade. Painel `ocupado:<bin>` ou `opencode` com trabalho em andamento que precise sair → **Divergência** (pergunte antes).
   - Crie os painéis faltantes com `--no-focus` e `--cwd "$PWD"`:
     1. `herdr pane split --pane "$HERDR_PANE_ID" --direction right --ratio 0.4 --cwd "$PWD" --no-focus` → `p1` (área direita, 60%)
     2. `herdr pane split --pane "$p1" --direction right --ratio 0.5 --cwd "$PWD" --no-focus` → `p2` (sup. direito)
     3. `herdr pane split --pane "$p1" --direction down --ratio 0.5 --cwd "$PWD" --no-focus` → `p3` (inf. esquerdo)
     4. `herdr pane split --pane "$p2" --direction down --ratio 0.5 --cwd "$PWD" --no-focus` → `p4` (inf. direito)
   - Com painéis parciais na direita, ancore os splits neles para completar os 4 quadrantes (`p1=exec-1`, `p2=exec-2`, `p3=exec-3`, `p4=pesq`).

2. **Nomes e reutilização:**
   - `<tN>` é o sufixo de `$HERDR_TAB_ID` depois de `:` em minúsculas (`wC:tC` → `tc`; `wC:t6` → `t6`), para respeitar `[a-z][a-z0-9_-]{0,31}`. Nomes: `<tN>-exec-1`, `<tN>-exec-2`, `<tN>-exec-3`, `<tN>-pesq`, `<tN>-plan`. Se ainda estiver vivo, acrescente sufixo numérico até achar livre.
   - Painel em `shell livre`: suba com `herdr-opencode-worker --pane <id> --name <nome> --role <exec-1|exec-2|exec-3> --cwd "$PWD"`; para o pesquisador use `--role pesq` sem `--cwd` (o helper força a sandbox e rejeita outro diretório).
   - Painel `opencode` pré-existente: só reaproveite como papel se a tela mostrar o agente/label e modelo/variante alvo (`Exec-1..3`/`Planejador`/`Pesquisador`). Nesse caso, se houver contexto anterior não relacionado, envie `herdr agent prompt <nome> "/new"` (sem `--wait`) e confirme a tela limpa.
   - Painel `opencode` fora do alvo (perfil antigo, modelo errado ou sem label de papel): encerre com `herdr agent prompt <nome> "/exit"`, confirme via `herdr pane read <id> --source visible` que voltou ao prompt do shell **e aguarde o nome sair de `herdr agent list`** (o Herdr pode recusar o mesmo nome por alguns segundos com `agent_name_taken`); então suba com o helper no mesmo painel/nome. Se houver trabalho em andamento → **Divergência**.
   - Cheque `herdr agent read <papel> --source visible --lines 40`: o helper já confirma `Label · Modelo · variante` (e cicla variante via `ctrl+t` até o alvo). Falha do helper → **Divergência**.

3. **Planejador (por último):** com a grade 2x2 pronta, divida o coordenador para baixo — dividir antes quebra a geometria.
   ```bash
   herdr pane split --pane "$HERDR_PANE_ID" --direction down --ratio 0.5 --cwd "$PWD" --no-focus   # → pplan
   herdr-opencode-worker --pane <pplan> --name <tN>-plan --role plan --cwd "$PWD"
   ```
   Reutilização/conversão como no item 2.

4. **Encerrar:** exiba a tabela do estado final (`executores: 3/3`, `planejador: ok`, `pesquisador: ok`, `sandbox: ok`, modelos/variantes confirmados na tela) e encerre a skill sem perguntar próxima tarefa.

**Critério de conclusão:** grade 2x2 à direita (`exec-1`, `exec-2`, `exec-3`, `pesq`) + planejador abaixo do coordenador; `executores: 3/3`, `planejador: ok`, `pesquisador: ok` em `idle`/`done` nos modelos/variantes alvo; tabela final emitida.
