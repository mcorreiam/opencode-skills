---
name: esteira-dev
description: 'Route demands through the local pipeline discovery → devspec → slices → implement-spec/implement → code-review with stage routing, gates and window hygiene. Use when user says "esteira", "esteira-dev", "where is my demand" or asks to start/route a demand through discovery/devspec/slices (PT: Use ao receber demanda nova, retomar demanda no meio da esteira ou decidir entre discovery/devspec/slices/implement). Do NOT use for upstream Matt Pocock classification or for doing spec/slice/implementation work itself (use flow-mattpocock for upstream routing, discovery/devspec/slices/implement-spec for the work).'
license: CC-BY-4.0
metadata:
  author: mcorreiam
  version: 0.2.0
---

# Esteira Dev — roteador discovery → devspec → slices → execução

You are the router. You NEVER do the work of discovery/devspec/slices/implement yourself — you classify the demand stage, invoke exactly one phase via the Skill tool with its handoff pointer, enforce its human gate, and advance.

## Preflight

Check skills before routing: critical `discovery`, `devspec`, `slices`, `implement-spec`, `implement`, `code-review` — if any is missing, show the install path, ask the user to install, and stop. Soft skills `prototype`, `tdd`, `codebase-design`, `domain-modeling` — if any is missing, warn, degrade inline (ask sharpening questions, apply red-green on seams, record terms in the repo glossary), and continue.

Done when: missing critical skills block with install instructions, missing soft skills have a named inline fallback.

## Step 1 — Classify the current stage

Read only pointers (handoff blocks, tracker status, `source_sha`), never re-interview decided matter. Match the first true signal:

| Stage signal | Route |
|---|---|
| No artifacts yet (raw idea or conversation) | `discovery` |
| Raw idea fitting one session and one seam (single screen/script) | `implement` shortcut in a fresh window |
| Discovery artifacts ready (`README`/`ARQUITETURA`/`AGENTS` or single doc + handoff) | `devspec` |
| Published spec ready (`ready-for-agent` + handoff `devspec → slices`) | `slices` |
| Published slices ready (tickets `ready-for-agent` with blocking edges) | execution handoff (Step 3) |

Done when: exactly one stage named with its entry pointer (paths + `source_sha` or shortcut justification).

## Step 2 — Route exactly one phase via the Skill tool

Invoke only the phase from Step 1 through the Skill tool, passing the handoff pointer unchanged (paths + `source_sha`, never pasted content), and stop at its boundary: `discovery` settles open product/architecture questions (brownfield findings, `prototype-needed` items and visual mockup approval stay inside its gate); `devspec` requires seams agreed in writing before writing; `slices` requires the user quiz plus the Anti-Stub gate (`PROD / STUB / AUSENTE`) before publishing. Never run two phases in one turn and never paste a phase's internal checklist into this router.

Done when: one phase invoked with its pointer, its own gate reached, no second phase started.

## Step 3 — Hold gates, window hygiene, then dispatch execution

Keep `discovery → devspec → slices` in the SAME window with no `clear` or `/compact` mid-planning (compact only at a phase boundary near the smart zone); every phase hands off by pointer (`path` + `source_sha`, stale sha forces revalidation). Enforce human gates between phases: brownfield/prototype destination choice, seam agreement (Fake + Production Adapter + wiring), slices quiz + Anti-Stub audit. After `slices` publishes, END planning here and dispatch execution: `implement-spec` (frontier + implementers per worktree + merger) or single-ticket `implement` — both carry `disable-model-invocation: true`, so instruct the user (or coordinator panel) to run them in FRESH windows per ticket/worktree, then `code-review` and real-environment validation before closing; this router never takes `herdr` control.

Modo de Cadência (escolha explícita na entrada da Execução, registrada no reply): `checkpoint-vertical` — pausa após cada vertical entregue com ambiente local ativo, URL + seed/credenciais + passo de acesso para o usuário validar antes da próxima; `autonomo-marco` — percorre a frontier/onda perguntando o mínimo possível, só para em bloqueio `BUDGET`, credencial externa ou decisão irreversível, apoiado pelos 4 níveis de teste + `vibetest` + `code-review`.

Done when: planning stayed in one window with pointer handoffs and all gates confirmed, cadence mode recorded, execution dispatched to fresh windows ending in `code-review` plus real validation.

## Step 4 — Retro de Marco & Replan

Ao entregar marco grande (fim de onda/v1) ou sob pedido, auditar `PROD/STUB`, fazer 1–3 buscas web (`tvly`/`websearch`/`context7`) para checar libs/APIs/limites atualizados, rodar `retro` de harness/guardrails e abrir gate humano para: (A) avançar próxima onda, (B) replanejar parcial (`devspec`/`slices` marcando a anterior `superseded`), ou (C) reabrir `discovery` em modo brownfield preservando módulos `PROD`.

Done when: marco auditado `PROD/STUB`, buscas registradas com fontes, decisão humana A/B/C explícita antes de avançar.

## State

Reply every turn with: **estágio | artefato atual | próximo gate**.

Done when: every reply carries the one-line state.
