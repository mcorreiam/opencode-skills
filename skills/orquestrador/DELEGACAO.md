# Delegação (referência do orquestrador)

Leitura para a conversa que planeja e delega. A prontidão da grade é feita pela skill `orquestrador`; aqui está o que vem depois.

## Planejamento

1. **Gate:** use o planejador quando a tarefa pedir **≥2 frentes independentes** ou decomposição real; com uma frente só, delegue direto a um executor.
2. **Prompt:** `herdr agent prompt <tN>-plan "<brief>"` (sem `--wait`) com objetivo, contexto do repo e restrições. O planejador opera em leitura: lê o repo e devolve briefs.
3. **Saída:** um brief por frente, cada um com objetivo, escopo (diretórios/arquivos isolados das demais frentes), restrições e critério verificável de pronto (teste ou comando). Aponte arquivos e linhas (`arquivo:linha`) em vez de colar o texto integral de um review.
4. **Uso:** envie cada brief **verbatim** ao executor. Brief ambíguo ou incompleto → devolva ao planejador ou consulte o usuário.

**Critério de conclusão:** um brief por frente, com escopo isolado e critério verificável de pronto.

## Fan-out / fan-in

1. **Fan-out:** `herdr agent prompt <papel> "<brief>"` (sem `--wait`) em paralelo, até 4 frentes. Cada brief leva:
   - objetivo e critério verificável de pronto;
   - escopo autorizado, isolado das demais frentes;
   - restrições: operar só no próprio escopo, com o controle do `herdr` no painel coordenador;
   - resposta: resumo curto e objetivo no terminal.
2. **Fan-in:** confirme `working`/`blocked` em `herdr agent list` e aguarde **cada** frente com `herdr agent wait <papel> --timeout 180000` — o Herdr não notifica sozinho. Retorne antes só com pedido explícito de acompanhamento em background.
   - `blocked`: leia `--source visible` e consulte o usuário antes de responder o diálogo.
   - `agent_prompt_stalled`, `timeout` ou `unknown`: leia `herdr agent get <papel>` e `--source visible`; reenvie no máximo 1 vez, e só com confirmação de que o prompt não entrou.
   - Falha ou rate-limit: consulte o usuário antes de trocar CLI ou modelo.
   - Contexto do worker perto do fim da janela: `herdr agent prompt <papel> "/new"` e reenvie o brief da frente, em vez de seguir acumulando.

**Critério de conclusão:** todas as frentes em `idle`/`done` com entrega reportada.

## Verificação e manutenção

1. Leia cada entrega com `herdr agent read <papel> --source recent-unwrapped --lines 120` (fallback em arquivo temporário, conforme `herdr/SKILL.md`, se vier cortada).
2. Valide alterações de código (`git status`, `git diff` ou testes) antes de consolidar ao usuário.
3. **`/new` de fim de rodada:** para cada agente usado (planejador e executores), envie `herdr agent prompt <papel> "/new"` (sem `--wait`) e confirme a tela limpa via `--source visible`. Os painéis ficam abertos.
4. Remova worktrees temporários após merge só quando nenhum painel aberto operar dentro deles; caso contrário, informe o caminho remanescente.

**Critério de conclusão:** entregas validadas e consolidadas, com planejador e 4 executores abertos e zerados via `/new`.
