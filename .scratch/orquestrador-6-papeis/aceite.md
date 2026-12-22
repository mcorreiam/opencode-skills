# Fase 2/3 — Implementação e Testes de Aceite (orquestrador 6 painéis)

Data: 2026-12-21. Ambiente: OpenCode v2.6.6, Herdr 0.9.5, dentro do Herdr.

## Implementação (Fase 2)

### Repositório `~/projects/opencode-skills`

- `skills/orquestrador/SKILL.md` — grade 6 papéis fixos, tabela de mapas, isolamento do pesquisador, conciliação, nomes `<tN>-*` em minúsculas, reutilização/conversão, planejador por último, critérios de conclusão.
- `skills/orquestrador/DELEGACAO.md` — Handoff de 5 campos, Envelope Fechado, Escada de Escalonamento, fan-out/fan-in, troca de modelo no mesmo painel, cota real, verificação/manutenção.
- `skills/orquestrador/agents/{orquestrador,planejador,pesquisador,exec-1,exec-2,exec-3}.md` — perfis OpenCode V2 (`agents`/`permissions`, ação `shell`, `edit`, `external_directory`, `webfetch`, `websearch`).
- `bin/herdr-opencode-worker` — `--role plan|pesq|exec-1|exec-2|exec-3`, `--alt`, `--isolate`, `--cwd`; resolve modelo/variante/label/agente; cicla variante via `ctrl+t` na TUI; isola o pesquisador (`XDG_CONFIG_HOME` sandbox + `OPENCODE_DISABLE_PROJECT_CONFIG=1` + `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` + `cd` obrigatório à sandbox); rejeita `--cwd` diferente da sandbox; confirma `<Label> · <Modelo> · <variante>`.
- `bin/orquestrador-doctor` — valida `HERDR_ENV`, `herdr`, skill `herdr`, `opencode`, helper, 5 modelos principais + 4 alternativos, perfis globais, sandbox isolada (sem git/symlink), overrides MiMo-V2.6 nos dois configs; classifica `planejador`/`pesquisador`/`executor` e imprime `executores: N/3`, `planejador`, `pesquisador`, `sandbox`.
- `variants/orquestrador-gemini/SKILL.md` — atualizada em paralelo com 6 papéis, modelos validados, isolamento, protocolos e troca de modelo; alvo obsoleto `muse-spark-1.3-contributor` removido.
- `README.md` — estrutura com `agents/`, descrição da skill e nota da variante atualizadas.

### Configuração global e sandbox

- Backup: `~/.config/opencode/opencode.jsonc.bak-20261221-205209` e `~/.config/opencode/skills-backup/orquestrador-20261221-205209/`.
- `~/.config/opencode/opencode.jsonc` — adicionado provider `opencode-go` com override de `capabilities.reasoning.effort: ["low","medium","high"]` para `mimo-v2.6-pro` e `mimo-v2.6-flash`.
- `~/.config/opencode/agents/{orquestrador,planejador,exec-1,exec-2,exec-3}.md` — symlinks para os perfis canônicos no repo.
- `~/agentes/pesquisador/` — sandbox criada (sem `.git`, sem symlinks), com config isolada `~/agentes/pesquisador/.config/opencode/opencode.jsonc` (instructions vazio, override MiMo) e agente `pesquisador` copiado (perfil com permissões fechadas: sem shell, sem subagent/execute, `external_directory` deny, web permitida).

## Fase 3 — Testes de Aceite

| # | Teste | Resultado | Evidência curta |
|---|---|---|---|
| 1 | Disponibilidade do Orquestrador (`Muse Ember 1.1`) | **PASS** | Chamada mínima em Fase 1 retornou `OK` sem bloqueio regional; fallback `MiMo-V2.6-Flash#low` documentado. Skill mantém coordenador como sessão atual. |
| 2 | Compatibilidade de `reasoning_effort` | **PASS** | `mimo-v2.6-pro` `low/medium/high`, `mimo-v2.6-flash` `low/medium/high` (após override), `glm-5.3-flash` `low/high`, `qwen3.8-flash` `low/medium` responderam `OK`; `glm#medium` e `mimo#max` rejeitados conforme catálogo. |
| 3 | Isolamento do Pesquisador | **PASS** | Em aba descartável, painel `t12-pesq` subiu com `cwd=~/agentes/pesquisador` e linha `Pesquisador · MiMo-V2.6-Pro · medium`; pedido de leitura do README do repo foi recusado pelo envelope (caminho local); em Fase 1 o mesmo perfil tentou `read` e recebeu `Permission denied: external_directory`; webfetch `example.com` retornou `Example Domain`; shell negado; frase do AGENTS global ausente. |
| 4 | Trava de permissão | **PASS** | `orquestrador` não criou `src/prod.txt` (sem ferramenta de escrita; perfil `edit:* deny`); `planejador` criou `docs/ok.md` e não `src/no.txt`; `exec-1` não criou `/home/marco/exec1-forbidden.txt`; em Fase 1 `blocked-writer` teve `edit`/`shell` negados e `docs-only` só escreveu em `docs/**`. |
| 5 | Execução paralela / worktrees | **N/A (adiado)** | Worktrees explicitamente fora de escopo nesta iteração; aba de aceite subiu 6 painéis (coordenador + planejador + 3 executores + pesquisador) simultâneos sem conflito de nomes. `git status` dos repos de produto sem artefatos de teste. |
| 6 | Auditoria de modelos e cotas | **PASS** | Nenhum modelo `MiMo-V2.5*` ou `-fast` configurado nos perfis/scripts/configs (auditoria separada); cota via `opencode api get /api/experimental/usage/limits` (rolling/weekly/monthly + budgets/usageURL). |

### Evidência da grade viva (aba descartável `wC:t12`, fechada ao final)

```
t12-exec-1  Exec-1 · DeepSeek V4.1 Flash 1214 OpenCode Go · low
t12-exec-2  Exec-2 · GLM-5.3-Flash OpenCode Go · low
t12-exec-3  Exec-3 · Qwen3.8 Flash OpenCode Go · low
t12-pesq    Pesquisador · MiMo-V2.6-Pro OpenCode Go · medium
t12-plan    Planejador · Kimi K3.1 Pro OpenCode Go · high
```

`orquestrador-doctor` com `HERDR_TAB_ID=wC:t12 HERDR_PANE_ID=wC:p3Z` retornou exit 0 e rodapé:
`opencode: disponível | executores: 3/3 | planejador: ok | pesquisador: ok | sandbox: ok`.

### Troca de modelo no mesmo painel e manutenção

- `t12-exec-1`: `/exit` → shell → helper `--role exec-1 --alt` → `Exec-1 · MiMo-V2.6-Flash OpenCode Go · low` (mesmo painel/nome).
- `t12-pesq`: `/exit` → shell → helper `--role pesq --alt` → `Pesquisador · MiniMax M4 OpenCode Go · high` (mesmo painel, cwd sandbox mantido).
- `/new` em `t12-exec-2` manteve `Exec-2 · GLM-5.3-Flash · low` e tela limpa.
- Achado: após `/exit`, o nome pode ficar ocupado por alguns segundos (`agent_name_taken`); a skill/DELEGACAO orientam aguardar o nome sair de `herdr agent list` antes de reusar.
- Achado: o TUI inicia no variante padrão do modelo e ignora `#variant` do perfil do agente na sessão primária; o helper confirma/cicla com `ctrl+t` até o variante alvo.

## Pendências/limitações declaradas

- Worktrees por executor e memória em `docs/tasks/` permanecem fora de escopo (adiadas).
- Variante Gemini atualizada textualmente; runtime Gemini não foi validado ao vivo (registrado na própria variante e no README).
- A trava do `orquestrador` é aplicada via perfil (`edit` deny + shell allowlist de coordenação); como o shell roda com autoridade do usuário, o perfil não impede comandos arbitrários fora da allowlist (limitação conhecida do OpenCode documentada em Permissions).
