---
name: slices
description: 'Slice a devspec into tracer-bullet vertical tickets with blocking edges, ready for implement with TDD on agreed seams. Use after devspec and before implement. (PT-BR: Fatie uma spec devspec em tickets tracer-bullet verticais com blocking edges, prontos para implement com TDD nas seams. Use após devspec e antes de implement. Gera .scratch/<feature>/issues/NN-slug.md ou issues no tracker.)'
license: CC-BY-4.0
metadata:
  author: mcorreiam
  version: 0.4.0
---

# Slices — Spec → Tickets Verticais (do Walking Skeleton ao Produto de Produção)

Fatie a spec publicada pela `devspec` em tickets verticais com **blocking edges**, dimensionados para **uma janela fresca**, prontos para `implement` com **TDD nas seams acordadas** e **invariantes como critérios** — cobrindo desde o *tracer-bullet* inicial até os **Production Adapters, fiação real em `cmd/`, UI operacional e deploy**.

> Vocabulário-âncora em inglês mantido de propósito (`tracer bullet`, `frontier`, `blocking edges`, `seam`, `ready-for-agent`) com explicação pt-BR — ancora o modelo pré-treinado melhor que neologismo traduzido.

## Princípios Inegociáveis

- **Vertical, nunca horizontal:** cada slice atravessa TODAS as camadas que toca (schema, API, UI, testes) num caminho estreito mas COMPLETO. Proibido fatiar por camada (T1=schema tudo, T2=API tudo).
- **Tracer-bullet é a Onda 1, nunca o produto final:** os primeiros slices podem usar um caminho estreito para provar as seams e os invariantes, mas o grafo de slices DEVE continuar em ondas subsequentes até substituir todos os stubs/fakes em `cmd/` por **Production Adapters reais**, bootstrap autônomo (`db.Open`), UI usável por humano e empacotamento operacional.
- **Zero código órfão ou stub em `cmd/` no fecho:** pacote que só é chamado por `*_test.go` (sem fiação em `cmd/` ou `server`), `staticGate` no-op em `cmd/main.go`, migration aplicada via `psql` manual fora do binário, ou página HTML que só faz `<pre>JSON.stringify</pre>` são classificados como `STUB`, nunca como produto `done`.
- **Demoável sozinho:** slice done = comportamento verificável end-to-end pela perspectiva do usuário.
- **Cabe numa fresca:** cada ticket é executável por um agente que nunca viu a spec, sem `compact` no meio. Estimativa > smart zone (~150k tokens) → split.
- **Edges, não ordem:** cada ticket declara `Blocked by`. A **frontier** (blockers done) é o que paraleliza.
- **Invariante vira critério:** todo invariante `INV<n>` da spec aparece como acceptance criterion com limiar exato + cenário `Given/When/Then` + fonte independente (anti-tautologia).
- **Zero invenção, zero apodrecimento:** sem file paths, sem snippets — EXCEÇÃO snippet-de-prototype que É a decisão (reduzido, citado). Paths-âncora vivem nas notas de exploration referenciadas por pointer, não no corpo do ticket.
- **Contrato despachável:** todo ticket sai com SCOPE out-of-scope + BUDGET ("se bloquear, devolva perguntas em vez de adivinhar") — pronto para `implement-spec` (frontier + implementers em background por worktree + merger + code-review final).

## Steps

### 1. Carregar contexto (thread OU spec publicada)

Trabalhe do que já está na conversa. Se o usuário passou ref (path da spec, nº/URL da issue), leia body + comments. Carregue também: bloco de handoff da `devspec` (`source` + `source_sha`), discovery (só por IDs), `GLOSSARY.md`/`CONTEXT.md`, ADRs, tracker config. NÃO re-entreviste o que a spec já decidiu. Se `source_sha` divergir do discovery atual, marque `stale` e peça revalidação antes de fatiar. Antes de fatiar, confirme que os arquivos-fonte da spec estão versionados e limpos (`git status --porcelain -- <sources>` vazio): fonte dirty/não-versionada não entra em worktree — commite na branch de integração primeiro ou registre exceção explícita no ticket 00.

Done when: stories `US01..n` + seams + invariantes `INV1..n` + tracker conhecido + fontes versionadas/limpas, sem nova rodada de grilling.

### 2. Explorar para prefactor (opcional, mas explícito)

Antes de fatiar, verifique o ambiente do slice 00: toolchain (`go version` ou equivalente) e banco (`select 1`) respondendo — sem isso, S00 nem começa. Se ainda não explorou o código, explore (fan-out: 1 `explore` por camada/área — schema, API, UI — em paralelo quando a spec tocar >1 área; cada um retorna arquivos-âncora + seams candidatas). Procure **prefactor** ("Make the change easy, then make the easy change"): se o código briga com a feature, o ticket 00 remodela primeiro. Classifique dependências (in-process / local-substitutable / remote-but-owned / true-external) para definir adapters de teste.

Done when: ticket 00 proposto ou descartado por escrito.

### 3. Draftar slices verticais em 4 Ondas + edges

Quebre em tickets verticais organizados em **4 Ondas de Maturidade** (para impedir que o projeto pare num *walking skeleton* com stubs):
- **Onda 1 — Walking Skeleton & Invariantes nas Seams:** `S00` (harness + baseline schema + fakes nas seams) seguido dos slices tracer-bullet que provam cada invariante `INV1..n` com FakeStore (offline) + PGStore (banco real). O `S00` exige: (a) check mecânico de fronteira do Monolito Modular (`internal/` em Go, `dependency-cruiser`/ESLint boundaries em TS, `import-linter` em Python) verde no CI; (b) quando houver UI, trava anti-hardcode de tokens (`stylelint color-no-hex` + script `check-tokens` bloqueando hex/rgb e paleta default fora do `:root`); (c) contrato executável de API (OpenAPI/JSON Schema/Zod) quando houver rota/porta; (d) comando único de subida local + seed determinístico de dev para acesso imediato.
- **Onda 2 — Production Adapters & Bootstrap Autônomo:**
  - `db.Open` no startup do binário aplicando `schema + migrations` embutidas (`embed.FS`) com verificação de `sha256` fail-closed (proibido depender de `psql` manual como solução de deploy).
  - Adapters reais das seams: clientes/pools LLM com rotação e failover, listeners de rede reais (ex.: proxy MITM + CA, `PinnedDialer` em `net/http`), processos/containers de sandbox/runner, criptografia de segredos (`keys/`) e autenticação.
- **Onda 3 — Motor Real, Vitrine Completa & UI Operacional (Zero Stub em `cmd/`):**
  - Remoção de qualquer `static*`, no-op ou regra hardcoded de `cmd/main.go`.
  - Conexão de todos os pacotes de `internal/` ao fluxo vivo do servidor/workers (nenhum pacote criado na Onda 1 pode ficar sendo chamado apenas por `*_test.go`).
  - UI real com navegação, formulários completos, tabelas/grafos e estados do Apêndice A (proibido entregar `<pre>JSON.stringify</pre>` como interface final de usuário).
- **Onda 4 — Empacotamento & Operação (Ops):** `Dockerfile`(s), `docker-compose.yml`, `.env.example`, `README.md`/`INSTALL.md` e smoke test E2E do stack completo (salvo corte explícito em *Out of Scope*).

Para cada ticket: **What to build** (comportamento end-to-end, perspectiva do usuário) + **Blocked by** (tickets que gateiam de verdade, ou `None`) + **Seam(s)** (Fake + Production Adapter) + **TDD plan** (4 níveis aplicáveis: unit offline + integração PG + contrato API quando houver rota/porta + teste de tela Playwright/`vibetest` quando houver tela `T<n>`, além de smoke vivo no binário; invariantes de janela temporal/quota exigem ainda fixtures adversariais nomeadas — evento passado×futuro, liga×copa, crash pós-chamada, dois donos/clubes no mesmo evento — fixture só-happy-path não prova limiar temporal nem ledger) + **Acceptance criteria** (checkboxes, cada um com limiar exato; invariantes como critérios negativos) + **Status: ready-for-agent** + **Parent** (ref da spec) + **SCOPE out** + **BUDGET**.

Regras de granularidade: se o ticket precisa de `compact` para ser entendido, split. Exceção **wide refactor**: sequenciar como **expand–contract** (expand ao lado do velho → migrates em batches por blast radius, cada um bloqueado pelo expand, CI verde batch a batch → contract bloqueado por todos os migrates; se nem batches ficam verdes sozinhos, integration branch + ticket final integrate-and-verify).

Exemplo ARTEX: não é "T1=Postgres, T2=API, T3=UI", nem parar no tracer-bullet de 18 rotas com `staticGate`. A Onda 1 prova `INV1..INV8` e as 5 portas mínimas; a Onda 2 constrói `db.Open` auto-migrante, `secret.key/jwt.key`, Bash AST gate + `PinnedDialer`, proxy MITM `:8788` + blobs e runner `:8789` uid `10001`; a Onda 3 liga o motor M1 (planner/worker/retester + LLM pool + SSE) e a UI operacional T1–T5 sem `JSON.stringify`; a Onda 4 fecha `Dockerfile` + `docker-compose.yml` + smoke E2E.

Done when: toda story da spec tem cobertura até o comportamento **PROD** (não só o stub da seam); todo ticket possui seu aceite; nenhum ticket horizontal.

### 4. Quiz com o usuário (iterar até aprovar)

Apresente a lista numerada **na mensagem** (tabela curta: Título / Blocked by / O que entrega). Na tool `question`, use pergunta CURTA (2–4 linhas, sem draft colado) + opções com label de 1–5 palavras. Nunca cole o draft dentro do campo `question` (renderiza sem formatação). Pergunte: granularidade ok? edges corretos (só dependência que realmente gateia)? merge/split? Formato de publicação (arquivo único vs 1-por-ticket)? Itere até aprovação explícita. NÃO publique antes do aprovo.

Done when: breakdown aprovado por escrito.

### 5. Publicar no tracker configurado

- **Tracker real (GitHub/GitLab/...)**: publique em ordem de dependência (blockers primeiro) para referenciar IDs; use blocking nativo onde houver; aplique `ready-for-agent`; inclua seção `Parent` (ref à spec). NÃO feche a spec.
- **Markdown local**: um arquivo por ticket em `.scratch/<feature-slug>/issues/NN-<slug>.md`, numerado `01..` em ordem de dependência, pelo template abaixo. Um ticket por arquivo, nunca arquivo único.
- Trabalhe a **frontier**: qualquer ticket com blockers done pode começar (cadeia linear = top-to-bottom). Lembre no fecho que a execução segue `implement-spec` (frontier + implementers por worktree + merger) — 3 linhas de pointer, sem duplicar o workflow.

Done when: tickets publicados, referenciáveis, `ready-for-agent`.

### 6. Auditoria Spec × Tickets + Gate Anti-Stub (`PROD / STUB / AUSENTE`)

Bata spec contra tickets (reviewer fresh-eyes ou auto com evidência por linha):
1. **Cobertura até PROD (não apenas Tracer-Bullet):** toda story `US<n>` chega ao comportamento real de produção até a última onda (ou parou num CRUD/fake)? Classifique cada módulo/story como `PROD coberto / STUB parcial / AUSENTE` — proibido aprovar enquanto houver `STUB` ou `AUSENTE` para itens dentro do escopo.
2. **Invariantes idênticos:** todo invariante `INV<n>` virou critério com limiar idêntico (sem número órfão)?
3. **Wiring & Runtime Parity Check (anti-código-órfão):**
   - Existe slice que conecta **todos** os pacotes de `internal/` no entrypoint `cmd/` (nenhum pacote pode ficar sendo chamado apenas por `*_test.go`)?
   - Existe slice que elimina 100% dos `static*`/fakes/regras hardcoded de `cmd/main.go`?
   - Existe slice para bootstrap autônomo do banco (`db.Open` com migrations embutidas + SHA-256 fail-closed, sem `psql` manual)?
4. **UI & Ops Check:** a UI final substitui qualquer placeholder `JSON.stringify` por interface utilizável com todos os estados do Apêndice A? Há slice para `Dockerfile`/`docker-compose.yml`/`.env.example`/`README.md` quando aplicável?
5. **Verticalidade, Janela e DAG:** nenhum ticket horizontal? Todo ticket cabe numa fresca? Edges formam DAG válido sem ciclo?
6. **Verificação em 4 níveis por slice:** cada ticket exige `gofmt/vet` + `testes unit/PG (-count=1 2x)` + `contrato API (OpenAPI/JSON Schema/Zod) quando houver rota/porta` + `teste de tela Playwright/`vibetest` quando houver tela `T<n>` + `smoke vivo no binário + linha confirmada no banco` + commit savepoint; no fecho da UI (Onda 3/4), `vibetest ux-audit` (`1920x1080` + `390x844`) sem `REPROVADO`, mantido como complemento — o critério de fechamento é a comparação print × mockup final aprovado (path + SHA-256), capturando prints nos viewports acordados do Apêndice A da spec/discovery e corrigindo divergências visuais ou registrando nova aprovação humana.

Apresente tabela e ajuste. Checklist (0/1/2, corte >= 16): 1. Todos verticais? 2. Todos demoáveis sozinhos? 3. Todos cabem numa fresca? 4. Edges corretos/DAG válido? 5. Invariantes como critérios com limiar? 6. Fonte independente por critério (anti-tautologia)? 7. Seams com Fake + Production Adapter? 8. Zero pacote órfão / zero stub em `cmd/` / bootstrap `db.Open` coberto? 9. UI real (sem `JSON.stringify` final) + Ops (`Dockerfile`/compose) cobertos? 10. Quiz feito antes de publicar?

Done when: zero story órfã, zero stub remanescente no fim da Onda 4, zero ticket horizontal, DAG válido, nota >= 16, aprovado.

---

## Adendo — Protocolo "achado no caminho" (implement/tdd)

Quando um slice trava num comportamento surpreendente (erro de driver/banco/lib, API que não faz o que a spec supunha), antes de inventar workaround ou devolver a pergunta crua:

1. **Reproduza no teste** (red mínimo que expõe o achado).
2. **Pesquise com budget 1–3 buscas**: primeiro `context7` (docs da lib), depois `tvly` → `trawl_search` top-level → `websearch`. Sem bloquear outros slices da frontier.
3. **Decida com fonte**: fix com fonte citada, ADR (se hard-to-reverse), ou corte + pergunta ao usuário **com evidência**.
4. **Registre no slice**: achado + fonte + decisão (vira prior art dos próximos slices e alimenta a fonte independente anti-tautologia).
5. **Idempotência de re-runs:** testes de integração usam IDs únicos por run.
6. **Fakes honestos:** fake com estado delega ao dono compartilhado (nunca recria por chamada); duplicação fake↔real exige teste de paridade.
7. **Proibido fechar projeto com Stubs em `cmd/`:** antes de encerrar a execução dos slices, audite `cmd/` + `internal/*/` classificando cada story/módulo em `PROD pronto / STUB fake / AUSENTE` com `arquivo:linha`. Se qualquer pacote de domínio não estiver fiado no binário real ou depender de `psql` manual / HTML placeholder, abra a onda seguinte de slices (`S16+`) antes de declarar `done`.

Casos que originaram a regra: S05 (NUL rejeitado em coluna `text` → separador `\x1e`; `pgx v5.13.0` resolvido via `go mod tidy`).

---

## Templates

<local-ticket-template>

```markdown
# NN: <Título do ticket>

**Parent:** <ref da spec>
**What to build:** <comportamento end-to-end, perspectiva do usuário>
**Seams:** <seams acordadas que este ticket exercita (M<n>)>
**TDD plan:** <4 níveis aplicáveis: unit + integração + contrato API se rota/porta + tela Playwright/vibetest se T<n>; fixture/fake na seam, sem rede externa>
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

<4 níveis aplicáveis: unit + integração + contrato API se rota/porta + tela Playwright/vibetest se T<n>; fixture/fake, sem rede>

## Acceptance criteria

- [ ] ...

## Blocked by

<refs ou "None (can start immediately)">

## Scope out / Budget

<o que não tocar> / <regra de parada>
```

</issue-template>
