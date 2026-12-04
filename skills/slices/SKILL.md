---
name: slices
description: 'Slice a devspec into tracer-bullet vertical tickets with blocking edges, ready for implement with TDD on agreed seams. Use after devspec and before implement. (PT-BR: Fatie uma spec devspec em tickets tracer-bullet verticais com blocking edges, prontos para implement com TDD nas seams. Use após devspec e antes de implement. Gera .scratch/<feature>/issues/NN-slug.md ou issues no tracker.)'
license: CC-BY-4.0
metadata:
  author: mcorreiam
  version: 0.1.0
---

# Slices — Spec → Tickets Tracer-Bullet Verticais

Fatie a spec publicada pela `devspec` em tickets **tracer-bullet** verticais, cada um com **blocking edges**, dimensionados para **uma janela fresca**, prontos para `implement` com **TDD nas seams acordadas** e **invariantes como critérios**.

> Vocabulário-âncora em inglês mantido de propósito (`tracer bullet`, `frontier`, `blocking edges`, `seam`, `ready-for-agent`) com explicação pt-BR — ancora o modelo pré-treinado melhor que neologismo traduzido.

## Princípios Inegociáveis

- **Vertical, nunca horizontal:** cada slice atravessa TODAS as camadas que toca (schema, API, UI, testes) num caminho estreito mas COMPLETO. Proibido fatiar por camada (T1=schema tudo, T2=API tudo).
- **Demoável sozinho:** slice done = comportamento verificável end-to-end pela perspectiva do usuário.
- **Cabe numa fresca:** cada ticket é executável por um agente que nunca viu a spec, sem `compact` no meio. Estimativa > smart zone (~150k tokens) → split.
- **Edges, não ordem:** cada ticket declara `Blocked by`. A **frontier** (blockers done) é o que paraleliza.
- **Invariante vira critério:** todo invariante `INV<n>` da spec aparece como acceptance criterion com limiar exato + cenário `Given/When/Then` + fonte independente (anti-tautologia).
- **Zero invenção, zero apodrecimento:** sem file paths, sem snippets — EXCEÇÃO snippet-de-prototype que É a decisão (reduzido, citado). Paths-âncora vivem nas notas de exploration referenciadas por pointer, não no corpo do ticket.
- **Contrato despachável:** todo ticket sai com SCOPE out-of-scope + BUDGET ("se bloquear, devolva perguntas em vez de adivinhar") — pronto para `implement-spec` (frontier + implementers em background por worktree + merger + code-review final).

## Steps

### 1. Carregar contexto (thread OU spec publicada)

Trabalhe do que já está na conversa. Se o usuário passou ref (path da spec, nº/URL da issue), leia body + comments. Carregue também: bloco de handoff da `devspec` (`source` + `source_sha`), discovery (só por IDs), `GLOSSARY.md`/`CONTEXT.md`, ADRs, tracker config. NÃO re-entreviste o que a spec já decidiu. Se `source_sha` divergir do discovery atual, marque `stale` e peça revalidação antes de fatiar.

Done when: stories `US01..n` + seams + invariantes `INV1..n` + tracker conhecido, sem nova rodada de grilling.

### 2. Explorar para prefactor (opcional, mas explícito)

Antes de fatiar, verifique o ambiente do slice 00: toolchain (`go version` ou equivalente) e banco (`select 1`) respondendo — sem isso, S00 nem começa. Se ainda não explorou o código, explore (fan-out: 1 `explore` por camada/área — schema, API, UI — em paralelo quando a spec tocar >1 área; cada um retorna arquivos-âncora + seams candidatas). Procure **prefactor** ("Make the change easy, then make the easy change"): se o código briga com a feature, o ticket 00 remodela primeiro. Classifique dependências (in-process / local-substitutable / remote-but-owned / true-external) para definir adapters de teste.

Done when: ticket 00 proposto ou descartado por escrito.

### 3. Draftar slices verticais + edges

Quebre em tickets tracer-bullet. Para cada um: **What to build** (comportamento end-to-end, perspectiva do usuário) + **Blocked by** (tickets que gateiam de verdade, ou `None`) + **Seam(s)** (das acordadas na spec) + **TDD plan** (fixture/fake na seam, sem rede) + **Acceptance criteria** (checkboxes, cada um com limiar exato; invariantes como critérios negativos) + **Status: ready-for-agent** + **Parent** (ref da spec) + **SCOPE out** + **BUDGET**.

Regras de granularidade: se o ticket precisa de `compact` para ser entendido, split. Exceção **wide refactor**: sequenciar como **expand–contract** (expand ao lado do velho → migrates em batches por blast radius, cada um bloqueado pelo expand, CI verde batch a batch → contract bloqueado por todos os migrates; se nem batches ficam verdes sozinhos, integration branch + ticket final integrate-and-verify).

Exemplo ARTEX: não é "T1=Postgres, T2=API, T3=UI". É "S01 finding com proof mínima aparece em `/findings` com `verified=false` (M4+M2+VIT)", "S02 quote verbatim vira `verified=true` (INV6)", "S03 reteste end-to-end" — cada um DB→API→UI→teste, com edges (S02 blocked by S01, S03 blocked by S02).

Done when: toda story da spec tem ≥1 ticket; todo ticket possui seu aceite; nenhum ticket horizontal.

### 4. Quiz com o usuário (iterar até aprovar)

Apresente a lista numerada **na mensagem** (tabela curta: Título / Blocked by / O que entrega). Na tool `question`, use pergunta CURTA (2–4 linhas, sem draft colado) + opções com label de 1–5 palavras. Nunca cole o draft dentro do campo `question` (renderiza sem formatação). Pergunte: granularidade ok? edges corretos (só dependência que realmente gateia)? merge/split? Formato de publicação (arquivo único vs 1-por-ticket)? Itere até aprovação explícita. NÃO publique antes do aprovo.

Done when: breakdown aprovado por escrito.

### 5. Publicar no tracker configurado

- **Tracker real (GitHub/GitLab/...)**: publique em ordem de dependência (blockers primeiro) para referenciar IDs; use blocking nativo onde houver; aplique `ready-for-agent`; inclua seção `Parent` (ref à spec). NÃO feche a spec.
- **Markdown local**: um arquivo por ticket em `.scratch/<feature-slug>/issues/NN-<slug>.md`, numerado `01..` em ordem de dependência, pelo template abaixo. Um ticket por arquivo, nunca arquivo único.
- Trabalhe a **frontier**: qualquer ticket com blockers done pode começar (cadeia linear = top-to-bottom). Lembre no fecho que a execução segue `implement-spec` (frontier + implementers por worktree + merger) — 3 linhas de pointer, sem duplicar o workflow.

Done when: tickets publicados, referenciáveis, `ready-for-agent`.

### 6. Auditoria Spec × Tickets (nosso diferencial — não pular)

Bata spec contra tickets (reviewer fresh-eyes ou auto com evidência por linha):
1. Toda story `US<n>` coberta?
2. Todo invariante `INV<n>` virou critério com número idêntico (sem número órfão)?
3. Nenhum ticket horizontal?
4. Todo ticket cabe numa fresca?
5. Edges formam DAG válido sem ciclo? Prefactor/expand-contract tratados?
6. Cada ticket nomeia `seam: M<n>` válida + verificação (comando/check e2e + commit como savepoint)?

Apresente tabela e ajuste. Checklist (0/1/2, corte >= 16): 1. Todos verticais? 2. Todos demoáveis sozinhos? 3. Todos cabem numa fresca? 4. Edges corretos/DAG válido? 5. Invariantes como critérios com limiar? 6. Fonte independente por critério (anti-tautologia)? 7. Seams das acordadas? 8. Prefactor/expand-contract tratados? 9. Templates + Parent + ready-for-agent? 10. Quiz feito antes de publicar?

Done when: zero story órfã, zero ticket horizontal, DAG válido, nota >= 16, aprovado.

---

## Adendo — Protocolo "achado no caminho" (implement/tdd)

Quando um slice trava num comportamento surpreendente (erro de driver/banco/lib, API que não faz o que a spec supunha), antes de inventar workaround ou devolver a pergunta crua:

1. **Reproduza no teste** (red mínimo que expõe o achado).
2. **Pesquise com budget 1–3 buscas**: primeiro `context7` (docs da lib), depois `tvly` → `trawl_search` top-level → `websearch`. Sem bloquear outros slices da frontier.
3. **Decida com fonte**: fix com fonte citada, ADR (se hard-to-reverse), ou corte + pergunta ao usuário **com evidência**.
4. **Registre no slice**: achado + fonte + decisão (vira prior art dos próximos slices e alimenta a fonte independente anti-tautologia).
5. **Idempotência de re-runs:** testes de integração usam IDs únicos por run.
6. **Fakes honestos:** fake com estado delega ao dono compartilhado (nunca recria por chamada); duplicação fake↔real exige teste de paridade.

Casos que originaram a regra: S05 (NUL rejeitado em coluna `text` → separador `\x1e`; `pgx v5.13.0` resolvido via `go mod tidy`).

---

## Templates

<local-ticket-template>

```markdown
# NN: <Título do ticket>

**Parent:** <ref da spec>
**What to build:** <comportamento end-to-end, perspectiva do usuário>
**Seams:** <seams acordadas que este ticket exercita (M<n>)>
**TDD plan:** <fixture/fake na seam, sem rede externa>
**Blocked by:** <NNs/títulos ou "None (can start immediately)">
**Scope out:** <o que NÃO tocar neste slice>
**Budget:** <se bloquear, devolva perguntas em vez de adivinhar>
**Status:** ready-for-agent

- [ ] <acceptance criterion 1 com limiar exato + Given/When/Then se cobre INV<n>>
- [ ] <criterion 2 ...>
```

</local-ticket-template>

<issue-template>

```markdown
## Parent

<ref da spec>

## What to build

<comportamento end-to-end, perspectiva do usuário>

## Seams

<seams acordadas>

## TDD plan

<fixture/fake, sem rede>

## Acceptance criteria

- [ ] ...

## Blocked by

<refs ou "None (can start immediately)">

## Scope out / Budget

<o que não tocar> / <regra de parada>
```

</issue-template>
