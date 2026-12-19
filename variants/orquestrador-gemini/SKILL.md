---
name: orquestrador
description: Prepara grade 2x2 com 4 executores opencode (muse-spark-1.3-contributor xhigh) no Herdr. Só prepara o ambiente, não executa tarefa nem pergunta próxima tarefa.
disable-model-invocation: true
---

# Orquestrador Principal (Herdr)

Você opera no **painel coordenador** (`$HERDR_PANE_ID`) em **escopo local** (`$HERDR_WORKSPACE_ID` / `$HERDR_TAB_ID`). Use `invoke_subagent` apenas quando painéis Herdr estiverem indisponíveis ou quando pedido.

## Objetivo e limite da skill

- **Objetivo:** deixar a **grade 2x2** pronta para o orquestrador delegar quando for possível. Nada além disso.
- **Limite:** ao concluir o Passo 2, encerre com o resumo do estado. NÃO pergunte qual é a próxima tarefa, NÃO sugira tarefa, NÃO inicie fan-out.
- **Por quê (técnica):** escrever o brief obriga o orquestrador a pensar melhor sobre a tarefa; receber o brief obriga o executor a pensar de novo em como executar. Esse diálogo entre agentes cria 2 verificações — o que precisa ser feito e o que foi feito — e é isso que melhora a programação multi-agentes. Mais desafiador por desenho.

Valide os pré-requisitos antes de operar (Passo 0). Fora do Herdr, informe e pare.

## Passo 0 — Pré-requisitos (verificação da skill `herdr`)

Não prossiga sem os 3 itens abaixo. Não instale nada sozinho; se faltar algo, informe e pare.

1. **Dentro do Herdr:** `test "${HERDR_ENV:-}" = 1`.
2. **Binário `herdr` no `PATH`:** `command -v herdr`.
   - Se ausente: pare e informe que é preciso instalar o Herdr CLI e abrir esta sessão dentro do Herdr.
3. **Skill `herdr` instalada:**
   - `/home/marco/.gemini/config/skills/herdr/SKILL.md`.
   - Se não existir: pare e informe que é preciso instalar/restaurar a skill `herdr` antes do orquestrador.
   - Se existir: consulte-a para topologia e fechamento, ciclo de vida e recuperação (detalhes abaixo).

Consulte [herdr/SKILL.md](/home/marco/.gemini/config/skills/herdr/SKILL.md) para:
- topologia e fechamento (`pane split`, `pane resize`, `pane close`, `worktree`);
- ciclo de vida e leitura (`agent start`, `agent prompt`, `agent wait`, `agent read`, `agent send-keys`);
- recuperação (`agent_not_ready`, `agent_prompt_stalled`, `agent_blocked`).

## Passo 1 — Diagnóstico (somente leitura)

Inspecione a aba atual e o `opencode` no `PATH`:

```bash
herdr pane list --workspace "$HERDR_WORKSPACE_ID"
herdr pane layout --pane "$HERDR_PANE_ID"
herdr agent list
command -v opencode
```

Para cada painel de `$HERDR_TAB_ID`, leia `herdr pane process-info --pane <id>` e classifique em 1 token: `coordenador` | `shell livre` | `ocupado:<bin>`.

Exiba tabela compacta (`<=80` cols):

```
| pane | tab | cwd (~24 chars, …) | estado | uso |
opencode: <disponível|ausente> | grade 2x2: <N>/4
```

Se `opencode` estiver ausente, encerre aqui.

**Critério de conclusão:** tabela em `<=80` cols com todos os painéis de `$HERDR_TAB_ID`, disponibilidade de `opencode` e lacunas para a **grade 2x2**.

## Passo 2 — Conciliação e Prontidão (último passo da skill)

**Alvo em `$HERDR_TAB_ID`:** **painel coordenador** à esquerda (`40%`) e **grade 2x2** à direita (`60%`, 2 em cima e 2 em baixo), com 4 agentes `opencode` em `opencode-go/muse-spark-1.3-contributor` (`xhigh`).

1. **Conciliar painéis:**
   - Preserve `$HERDR_PANE_ID` e reaproveite painéis `opencode` ou `shell livre` já posicionados na área direita.
   - Feche painéis `shell livre` excedentes (`herdr pane close <id>`) que ultrapassem os 4 executores ou quebrem a **grade 2x2**.
   - Se houver painel excedente em `ocupado:<bin>`, consulte o usuário (`ask_question` quando disponível) antes de fechar.
   - Crie os painéis faltantes com `--no-focus` e `--cwd "$PWD"` (`--ratio` define a proporção do painel existente):
     1. `herdr pane split --pane "$HERDR_PANE_ID" --direction right --ratio 0.4 --cwd "$PWD" --no-focus` → `p1` (área direita, 60%)
     2. `herdr pane split --pane "$p1" --direction right --ratio 0.5 --cwd "$PWD" --no-focus` → `p2` (sup. direito)
     3. `herdr pane split --pane "$p1" --direction down --ratio 0.5 --cwd "$PWD" --no-focus` → `p3` (inf. esquerdo)
     4. `herdr pane split --pane "$p2" --direction down --ratio 0.5 --cwd "$PWD" --no-focus` → `p4` (inf. direito)
   - Se já houver painéis parciais na área direita, ancore os splits neles para completar os 4 quadrantes.

2. **Subir e verificar os 4 agentes:**
   - Em cada quadrante em `shell livre`, execute `herdr agent start <papel> --kind opencode --pane <id>` (`worker-1` a `worker-4`). Em `agent_not_ready`, inspecione `--source visible` e consulte o usuário antes de enviar teclas.
   - Aguarde todos em `idle`/`done` (`herdr agent wait <papel> --timeout 60000`) e leia `herdr agent read <papel> --source visible` nos 4 para confirmar `Muse Spark 1.3 Contributor` (`OpenCode Go`) e variante `xhigh`; se algum divergir, informe o usuário antes de prosseguir.

3. **Avaliar `/new` nos reutilizados:**
   - Para cada `opencode` pré-existente, leia `--source visible`: se houver contexto de trabalho anterior não relacionado, envie `herdr agent prompt <papel> "/new"` (sem `--wait`) e confirme a tela limpa via `--source visible`; preserve o contexto apenas se a frente continuar diretamente o trabalho aberto ali.

4. **Encerramento obrigatório (sem puxar tarefa):**
   - Com a grade pronta, encerre a skill aqui com tabela do estado final (`grade 2x2: 4/4`, modelo/variante confirmados).
   - NÃO pergunte qual a próxima tarefa. NÃO alinhe tarefa, escopo ou estratégia de colisão (`particionamento` vs `worktree`) agora — isso acontece só quando o orquestrador for delegar, fora da skill.

**Critério de conclusão:** **grade 2x2** completa (`40%`/`60%`), 4 `opencode` em `idle`/`done` confirmados no modelo e variante alvo, skill encerrada sem perguntar próxima tarefa.

## Uso posterior (fora da skill — não executar automaticamente)

Os Passos 3 e 4 abaixo são referência para quando o orquestrador for delegar, em outra conversa. A skill NÃO os executa.

### Fan-out / fan-in (referência)

1. **Fan-out:** envie `herdr agent prompt <papel> "<brief>"` (sem `--wait`) em paralelo para as frentes necessárias (até 4). Todo **brief de delegação** contém:
   - **Objetivo** e critério verificável de pronto;
   - **Escopo** (diretório/arquivos autorizados, isolado das demais frentes);
   - **Restrições** (operar só no próprio escopo e manter o controle do `herdr` exclusivo do **painel coordenador**);
   - **Resposta:** resumo curto e objetivo no terminal.
2. **Fan-in:** confirme `working`/`blocked` via `herdr agent list` e aguarde com `herdr agent wait <papel> --timeout 180000`.
   - Em `blocked`: leia `--source visible` e consulte o usuário antes de responder qualquer diálogo.
   - Em `agent_prompt_stalled`, `timeout` ou `unknown`: leia `herdr agent get <papel>` e `--source visible` antes de agir; faça no máximo 1 reenvio se confirmar que o prompt não entrou.
   - Em falha ou rate-limit de executor, consulte o usuário antes de trocar CLI ou modelo.

**Critério de conclusão:** todas as frentes acionadas em `idle`/`done` com entrega reportada.

### Verificação e Manutenção (referência)

1. Leia cada entrega com `herdr agent read <papel> --source recent-unwrapped --lines 120` (use fallback em arquivo temporário de `herdr/SKILL.md` se vier cortada).
2. Valide alterações de código (`git status`, `git diff` ou testes) antes de consolidar ao usuário.
3. **Manutenção permanente:** mantenha o **painel coordenador** e os 4 painéis da **grade 2x2** sempre abertos ao final. Para cada `opencode` utilizado na rodada, envie `herdr agent prompt <papel> "/new"` (sem `--wait`) e confirme via `--source visible` que voltou limpo para a próxima rodada.
4. Remova worktrees temporários após merge apenas quando nenhum painel aberto operar dentro deles; caso contrário, informe o caminho remanescente.

**Critério de conclusão:** entregas validadas e consolidadas, com os 4 painéis da **grade 2x2** abertos e zerados via `/new`.
