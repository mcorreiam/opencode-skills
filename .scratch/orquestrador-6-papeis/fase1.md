# Fase 1 — Pesquisa e verificação (orquestrador 6 painéis)

Data: 2026-12-21. Ambiente: OpenCode v2.6.6, Herdr 0.9.5, dentro do Herdr (`HERDR_ENV=1`).

## Resumo executivo

- **Catálogo e modelos:** todos os IDs do mapa existem no `opencode-go`, incluindo `qwen3.8-flash` (adicionado pelo usuário).
- **Muse Ember 1.1:** chamada mínima respondeu `OK`; **sem bloqueio regional** nesta rede (Brasil). Fallback `mimo-v2.6-flash#low` permanece documentado.
- **Divergências de variantes (importantes):**
  - `mimo-v2.6-pro` e `mimo-v2.6-flash` **não expõem variantes por padrão** (`#low/#medium/#high/#max` → `Variant unavailable`). É possível expor `low/medium/high` via override em `providers.opencode-go.models.<id>.capabilities.reasoning.effort = ["low","medium","high"]`; testado em config de projeto e as três passaram.
  - `glm-5.3-flash` não tem `#medium` (esforços reais: `low`, `high`, `max`). Ajustado: `exec-2` usa `#low` por padrão e `#high` em bug difícil.
  - `qwen3.8-flash` não tem `#high` (esforços reais: `low`, `medium`, `xhigh` + `toggle: true` → `none`). Ajustado: `exec-3` usa `#low` e `#medium` em layout complexo.
  - `muse-ember-1.1` tem `minimal/low/medium/high/xhigh/max`; usado sem variante.
  - `kimi-k3.1-pro` (`low/high/max`), `minimax-m4` (`low/medium/high/xhigh/max`) e `deepseek-v4.1-flash` (`low/high/max`) testados com `#high`/`#low` conforme o mapa.
- **Isolamento do pesquisador:** validado. O serviço compartilhado do OpenCode ignora `XDG_CONFIG_HOME` por comando; é preciso `XDG_CONFIG_HOME` isolado + `opencode --standalone` + `OPENCODE_DISABLE_PROJECT_CONFIG=1` + `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1`. Com isso:
  - `opencode debug agents --standalone` mostrou só built-ins + `pesquisador` (sem agentes/plugins/MCP globais).
  - `webfetch https://example.com` funcionou (título `Example Domain`).
  - leitura de arquivo do repo foi negada: `Permission denied: external_directory`.
  - leitura de arquivo da sandbox funcionou (`MARCADOR_SANDBOX_OK`).
  - `shell` foi negado (`SHELL_NEGADO`, arquivo não criado).
  - a frase-marcador do AGENTS global (`Trawl key lives in the Cofre`) não apareceu nas instruções do modelo (resposta `NAO`).
- **Agentes nomeados e permissões V2:** validados em projeto temporário com `.opencode/agents/<id>.md` usando `agents`/`permissions` V2:
  - `edit:* deny` + `edit:docs/** allow` permitiu criar `docs/ok.md` e negou `src/no.txt` (`Permission denied: edit`).
  - `shell:* deny` impediu criação de arquivo via shell.
  - `opencode run --standalone --agent <id>` funcionou; sem `--agent`, `OPENCODE_CONFIG_CONTENT='{"default_agent":"<id>"}'` selecionou o agente correto no TUI/CLI.
  - O `opencode` interativo (TUI) não aceita `--agent`; seleção por `default_agent` via `OPENCODE_CONFIG_CONTENT` ou `/agents` no TUI.
- **Cota:** comando real `opencode api get /api/experimental/usage/limits` retornou:
  ```json
  {"go":{"rolling":{"percent":1,"limited":false},"weekly":{"percent":0,"limited":false},"monthly":{"percent":8,"limited":false}},"budgets":[]}
  ```
  além de `usageURL` do workspace. `opencode.allowance` é campo de resposta da API de inferência Go, não chave de config. `GET https://opencode.ai/inference/go/v1/usage` com a chave do `auth.json` retornou `api_key_expired`; usar o endpoint da CLI acima (ou chave pessoal/service-account válida no Console).
- **Herdr:** `herdr pane split` aceita `--cwd`, `--env`, `--ratio`, `--no-focus`; `herdr pane run` permite exportar env no painel antes do `herdr agent start --kind opencode`. `herdr agent start` não tem flag de env/agent; o env vai pelo shell do painel (como o helper atual já faz com `OPENCODE_CONFIG_CONTENT`).

## Evidências de chamadas mínimas

Todas com `opencode run --archived --model <spec> "Responda apenas com a palavra OK..."`:

| Spec | Resultado |
|---|---|
| `opencode-go/muse-ember-1.1` | OK |
| `opencode-go/kimi-k3.1-pro#high` | OK |
| `opencode-go/minimax-m4#high` | OK |
| `opencode-go/deepseek-v4.1-flash#low` | OK |
| `opencode-go/glm-5.3-flash#low` | OK |
| `opencode-go/glm-5.3-flash#high` | OK |
| `opencode-go/glm-5.3-flash#medium` | `Variant unavailable` (não existe) |
| `opencode-go/qwen3.8-flash#low` | OK |
| `opencode-go/qwen3.8-flash#medium` | OK (com config) |
| `opencode-go/mimo-v2.6-pro#low/#medium/#high` | OK somente com override de capabilities |
| `opencode-go/mimo-v2.6-flash#low/#medium` | OK somente com override de capabilities |
| `opencode-go/mimo-v2.6-pro#max` | `Variant unavailable` |
| `opencode-go/mimo-v2.5*` | ausente do catálogo |

## Implicações para a implementação

1. Adicionar o override de effort do MiMo na config global (com backup) e na config isolada do pesquisador.
2. Usar o mapa ajustado: `exec-2` GLM `#low` (não `medium`); `exec-3` Qwen `#low`/`#medium` (não `high`); `pesq` MiMo `#medium` (após override).
3. O helper `--isolate` precisa setar `XDG_CONFIG_HOME` + `OPENCODE_DISABLE_PROJECT_CONFIG=1` + `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` e rodar `opencode --standalone`; sem isso o isolamento falha silenciosamente (o serviço compartilhado lê a config global).
4. Perfis de agente devem usar schema V2 (`agents`/`permissions`, ação `shell`); o config global legado (`agent`/`permission`) continua carregando, mas não deve ser usado nos novos perfis.
5. Para selecionar agente nomeado no painel TUI, usar `default_agent` via `OPENCODE_CONFIG_CONTENT`; o TUI não aceita `--agent` na linha de comando.
6. Documentar a consulta de cota com `opencode api get /api/experimental/usage/limits`.
