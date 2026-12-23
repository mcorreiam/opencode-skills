---
name: vibetest-server
description: Operate the VibeTest Server web audit service — start it locally, run URL audits via REST or MCP, and consume reports/findings/case runs. Use when testing a live URL, reproducing a finding, or promoting a case to `.vibetest/suite/`.
---

# VibeTest Server

Serviço self-hosted que recebe uma URL e roda pipeline autônomo (funcional + UX/UI + performance + segurança), devolvendo relatório HTML/Markdown e expondo REST + MCP. Repo: `~/projects/vibetest-server`. Fonte de verdade atual: `AGENTS.md`, `README.md`, `GLOSSARY.md`, `docs/specs/http-routes.md`, `docs/specs/test-assets.md`, `src/mcp/README.md` (a wiki do segundo-cérebro está defasada: fala 6 tools, o código já tem 9 + alias).

## Serviço local

- URL padrão: `http://127.0.0.1:${PORT:-3002}` (`.env` local usa `PORT=3002`).
- Token: `VIBETEST_TOKEN` no `~/projects/vibetest-server/.env`; leia para variável de ambiente, **nunca imprima o valor** em saída, log ou relatório.
- Antes de subir, verifique se já responde: `curl -fsS http://127.0.0.1:3002/api/health`.
- Subir (o servidor não carrega `.env` sozinho):

```bash
cd ~/projects/vibetest-server
set -a; . ./.env; set +a
node dist/index.js   # se src/ mudou: pnpm build antes
```

O `.env` local tem `VIBETEST_ALLOW_LOOPBACK=1`, então alvos em `localhost` são aceitos neste serviço; fora dele, o anti-SSRF bloqueia loopback/redes privadas.

## REST (recomendado para o QA)

Carregue `BASE`, `TOKEN` e `AUTH` a partir do `.env` sem ecoar:

```bash
cd ~/projects/vibetest-server
set -a; . ./.env; set +a
BASE="http://127.0.0.1:${PORT:-3002}"
AUTH="Authorization: Bearer $VIBETEST_TOKEN"
```

1. **Iniciar auditoria:** `curl -fsS -X POST "$BASE/api/audits" -H "$AUTH" -H 'Content-Type: application/json' -d '{"url":"http://localhost:3000","mode":"full","maxPages":10,"maxDepth":3,"maxSpendUsd":0.50}'`
   - `mode`: `full` (padrão), `fluxo` (3 páginas, fluxo transacional) ou `superficie` (30 páginas, institucional).
   - Devolve `{ auditId, jobId, status: "queued" }`. Teto de gasto LLM em `maxSpendUsd` (padrão `$0.50`).
2. **Acompanhar:** `GET /api/audits/<auditId>` (status/stage) e `GET /api/audits/<auditId>/findings` (achados ordenados por severidade).
3. **Consumir:** `GET /api/audits/<auditId>/report.md` (markdown prompt-ready com evidências e remediação), `GET /api/audits/<auditId>/report.html` (10 abas), `GET /api/audits/<auditId>/approvals` e `POST /api/audits/<auditId>/approve-budget` se pausar em `paused_awaiting_approval`.
4. **Caso pontual:** `POST /api/cases/run` com `{ "url", "scenario", "steps"?, "authUsername", "authPassword", "authLoginUrl" }`. Retorna `200` mesmo quando o caso falha — inspecione `result.status`/`result.error`. `steps` seguem `PlanStepSchema` (mínimo 1 `assertion` com evidência observável).
5. **Promover:** `POST /api/audits/<auditId>/promote` (`{ "caseId" }`) grava YAML em `.vibetest/suite/`; `POST /api/audits/<auditId>/promote-finding` (`{ "findingId" }`) faz o mesmo para achado de segurança. Casos com Test Assets respondem `409 ASSET_BACKED_CASE_NOT_PORTABLE`.

Análises canônicas para filtrar achados: `functional`, `ux_flow`, `ui_visual`, `accessibility`, `performance`, `security`.

## MCP (SSE)

- Endpoint: `GET /mcp` (SSE) + `POST /mcp/messages?sessionId=<id>`, ambos com `Authorization: Bearer $VIBETEST_TOKEN`.
- Bridge stdio incluído no repo: `VIBETEST_URL="http://127.0.0.1:3002/mcp" VIBETEST_TOKEN=... node scripts/mcp-bridge.mjs` (expõe as tools MCP do servidor a um cliente stdio).
- Tools: `vibetest_audit_start`, `vibetest_audit_status`, `vibetest_audit_get_markdown`, `vibetest_audit_findings`, `vibetest_audit_approve_budget`, `vibetest_promote_case`, `vibetest_promote_finding`, `vibetest_case_run` (alias `vibetest_test_run`) e `vibetest_ux_audit` (alias legado).

## Limites e segurança

- Não use `allowActiveSecurity`, Dynamic Pentest destrutivo, `disposable_sandbox` ou promoção que altere produção sem consentimento explícito no brief.
- Nunca grave/ecoe `VIBETEST_TOKEN`, `OPENROUTER_API_KEY` ou credenciais de login em relatórios, arquivos ou mensagens.
- Evidência de falha = trecho do `report.md`/`findings` com severidade, seletor/rota, status HTTP/log relevante e screenshot quando houver.
- Para teste de UI local rápido (intent tests, `ux-audit`), use a skill irmã `vibetest`.
