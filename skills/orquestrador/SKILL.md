---
name: orquestrador
description: Prepara grade 2x2 com 4 executores opencode no Herdr. Só prepara o ambiente, não executa tarefa nem pergunta próxima tarefa.
disable-model-invocation: true
---

# Orquestrador Principal (Herdr)

**Alvo dos executores:** padrão definido no helper `herdr-opencode-worker` (veja com `herdr-opencode-worker --defaults`); 4 agentes `opencode`.

Você opera no **painel coordenador** (`$HERDR_PANE_ID`) em **escopo local** (`$HERDR_WORKSPACE_ID` / `$HERDR_TAB_ID`). Use a ferramenta de subagente (`subagent`) apenas quando painéis Herdr estiverem indisponíveis ou quando pedido.

## Objetivo e limite da skill

- **Objetivo:** deixar a **grade 2x2** pronta para o orquestrador delegar quando for possível. Nada além disso.
- **Limite:** ao concluir o Passo 2, encerre com o resumo do estado. NÃO pergunte qual é a próxima tarefa, NÃO sugira tarefa, NÃO inicie fan-out.
- **Por quê (técnica):** escrever o brief obriga o orquestrador a pensar melhor sobre a tarefa; receber o brief obriga o executor a pensar de novo em como executar. Esse diálogo entre agentes cria 2 verificações — o que precisa ser feito e o que foi feito — e é isso que melhora a programação multi-agentes. Mais desafiador por desenho.

Valide os pré-requisitos antes de operar (Passo 0). Fora do Herdr, informe e pare.

## Passo 0 — Pré-requisitos (verificação da skill `herdr`)

Não prossiga sem os 4 itens abaixo. Não instale nada sozinho; se faltar algo, informe e pare.

1. **Dentro do Herdr:** `test "${HERDR_ENV:-}" = 1`.
2. **Binário `herdr` no `PATH`:** `command -v herdr`.
   - Se ausente: pare e informe que é preciso instalar o Herdr CLI e abrir esta sessão dentro do Herdr.
3. **Skill `herdr` instalada (uma das duas):**
   - `~/.config/opencode/skills/herdr/SKILL.md` ou `~/.gemini/config/skills/herdr/SKILL.md`.
   - Se nenhuma existir: pare e informe que é preciso instalar/restaurar a skill `herdr` antes do orquestrador.
   - Se existir: consulte-a para topologia e fechamento, ciclo de vida e recuperação (detalhes abaixo).
4. **Helper e modelo alvo disponíveis:** `command -v herdr-opencode-worker` e
   ```bash
   read -r ALVO_MODEL ALVO_VARIANT < <(herdr-opencode-worker --defaults)
   opencode models | grep -qx "$ALVO_MODEL"
   ```
   - Se o helper faltar ou o modelo não estiver no catálogo: pare e consulte o usuário antes de criar painéis. O OpenCode faz fallback silencioso quando o modelo configurado não existe, então o alvo precisa ser confirmado no catálogo antes de subir os workers.

Consulte a skill `herdr` (`~/.config/opencode/skills/herdr/SKILL.md` ou `~/.gemini/config/skills/herdr/SKILL.md`) para sintaxe e semântica de todos os comandos `herdr` citados abaixo — ela é a fonte da verdade, não este arquivo.

## Passo 1 — Diagnóstico (somente leitura)

Inspecione a aba atual e o `opencode` no `PATH` (filtre pelo `tab_id` para não despejar o workspace inteiro no contexto):

```bash
herdr pane layout --pane "$HERDR_PANE_ID"
herdr pane list --workspace "$HERDR_WORKSPACE_ID" | jq -r --arg t "$HERDR_TAB_ID" '.result.panes[] | select(.tab_id==$t) | [.pane_id, (.agent // "-"), (.agent_status // "-"), .cwd] | @tsv'
herdr agent list | jq -r --arg t "$HERDR_TAB_ID" '.result.agents[] | select(.tab_id==$t) | [(.name // "-"), .pane_id, .agent, .agent_status, .cwd] | @tsv'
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

**Alvo em `$HERDR_TAB_ID`:** **painel coordenador** à esquerda (`40%`) e **grade 2x2** à direita (`60%`, 2 em cima e 2 em baixo), com 4 agentes `opencode` no modelo/variante padrão do helper `herdr-opencode-worker`.

1. **Conciliar painéis:**
   - Preserve `$HERDR_PANE_ID` e reaproveite painéis `opencode` ou `shell livre` já posicionados na área direita.
   - Feche painéis `shell livre` excedentes (`herdr pane close <id>`) que ultrapassem os 4 executores ou quebrem a **grade 2x2**.
   - Se houver painel excedente em `ocupado:<bin>`, consulte o usuário (`question` quando disponível) antes de fechar.
   - Crie os painéis faltantes com `--no-focus` e `--cwd "$PWD"` (`--ratio` define a proporção do painel existente):
     1. `herdr pane split --pane "$HERDR_PANE_ID" --direction right --ratio 0.4 --cwd "$PWD" --no-focus` → `p1` (área direita, 60%)
     2. `herdr pane split --pane "$p1" --direction right --ratio 0.5 --cwd "$PWD" --no-focus` → `p2` (sup. direito)
     3. `herdr pane split --pane "$p1" --direction down --ratio 0.5 --cwd "$PWD" --no-focus` → `p3` (inf. esquerdo)
     4. `herdr pane split --pane "$p2" --direction down --ratio 0.5 --cwd "$PWD" --no-focus` → `p4` (inf. direito)
   - Se já houver painéis parciais na área direita, ancore os splits neles para completar os 4 quadrantes.

2. **Subir e verificar os 4 agentes:**
   - **Nomes únicos:** nome de agente é único no workspace/servidor. Confira `herdr agent list` e use um prefixo da aba/projeto (`<prefixo>-1`…`<prefixo>-4`, ex.: `segundo-1`). Se um nome já estiver vivo em outra aba, escolha outro prefixo livre antes de iniciar.
   - Em cada quadrante em `shell livre`, suba o worker com o helper — ele exporta `OPENCODE_CONFIG_CONTENT` com o modelo/variante padrão, inicia `opencode --standalone`, aguarda `idle`, dispensa o modal `What's new` e confere a linha `Build · <modelo> · <variante>` com retry curto:
     ```bash
     herdr-opencode-worker --pane <id> --name <papel>
     ```
     O `opencode` interativo não aceita `--model` na raiz, o serviço em background ignora `OPENCODE_CONFIG_CONTENT` e o `#variant` só é retido em `agent.build.model` (detalhes no próprio helper). Em `agent_not_ready`, inspecione `--source visible` e consulte o usuário antes de enviar teclas.
   - Confirme que os 4 helpers retornaram `ok`. Se algum falhar (modelo/variante divergente ou tela sem a linha de status), leia `herdr agent get <papel>` e `herdr agent read <papel> --source visible --lines 40` e informe divergência ao usuário antes de prosseguir.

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
2. **Fan-in (bloqueante e obrigatório):** confirme `working`/`blocked` via `herdr agent list` e aguarde **cada** frente com `herdr agent wait <papel> --timeout 180000`. Nunca devolva ao usuário com frentes ainda em `working` — o `wait` é o gatilho de conclusão, o Herdr não notifica sozinho. Só retorne antes se o usuário pediu explicitamente acompanhamento em background.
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
