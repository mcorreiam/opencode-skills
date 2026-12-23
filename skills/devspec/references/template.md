# DevSpec — Template canônico 7+2 (referência disclosed)

> Lido sob demanda pela skill `devspec`. Ordem rígida, sem seção extra, sem renomear. pt-BR técnico. Entrada por `path` + `source_sha`, nunca por colagem.

```yaml
---
artifact: devspec
version: 0.4.0
source: <path do discovery>
source_sha: <sha256 ou git rev do source na geração>
status: draft | approved | stale | superseded
---
```

## 1. Problem Statement

Problema da perspectiva do usuário, 3–8 linhas. Sem decisão técnica, sem stack.

## 2. Solution

Solução da perspectiva do usuário, sem jargão de implementação. O que muda na vida do operador.

## 3. User Stories

Lista LONGA numerada. Formato fixo:

```
US01. Como <ator>, quero <comportamento>, para <benefício>.
```

Regras:
- Uma por comportamento; cada uma testável sem ler código.
- Cobrir TODOS os pilares `P1..n` + invariantes como stories negativas. Ex.: "US07. Como operador, quero que finding sem proof fique `unverified`, para nunca exportar achado sem recibo. (cobre INV6)".
- Cada story carrega os IDs que toca: `(P<n>, T<n>, M<n>, PORT<n>, INV<n>)`.

## 4. Implementation Decisions

- Módulos criados/modificados `M1..n` + interfaces modificadas.
- ADRs da área respeitados (ou novos, só se baterem as 3 condições).
- Schema changes + API contracts + interações específicas.
- Stack e restrições (linguagem, banco, deps externas allow/deny).
- Mapa Módulo→Fase (qual `M<n>` construído/estendido em qual `F<n>`).
- **Runtime Wiring, Bootstrap & Operação (obrigatório para evitar binário stub):**
  - Como o binário inicializa o banco sozinho (`db.Open` aplicando schema + migrations embutidas com SHA-256 fail-closed, sem depender de `psql` manual).
  - Quais listeners/processos sobem em produção (ex.: HTTP `:8787`, proxy `:8788`, runner `:8789`), como chaves/segredos são carregados e como cada módulo `M1..Mn` é fiado em `cmd/` sem no-ops/hardcodes.
  - Artefatos operacionais esperados no fecho (`Dockerfile`, `docker-compose.yml`, `.env.example`, `README.md`/`INSTALL.md`), a menos que explicitamente cortados em `6. Out of Scope`.
- Garantias por Porta (idempotência, retries, timeouts, paginação, auth).
- **Monolito Modular (regras mecânicas, sem exceção silenciosa):**
  - Fronteira mecânica de imports entre `M1..Mn`: módulo só consome outro via sua `INTERFACE` pública acordada; import direto de internals de outro módulo é violação e deve estar listado em "Arquivos que NÃO devem mudar" como guarda.
  - Zero FK cruzada entre módulos: nenhuma tabela de um `M<n>` referencia por FK tabela de outro `M<m>`; integração inter-módulos é por ID opaco + leitura via porta/interface, nunca por join/FK.
  - Topologia front↔back acordada: para cada `T<n>` declarar qual `M<n>`/`PORT<n>` a serve (REST/RPC/evento), formato de erro e estratégia de fallback Plano B — sem tela órfã de backend nem rota órfã de tela.
- Arquivos que NÃO devem mudar (lista explícita).
- SEM file paths, SEM snippets — EXCEÇÃO: snippet-de-prototype que É a decisão (state machine, reducer, schema, type shape), reduzido e citado com origem.

## 5. Testing Decisions

- O que faz um bom teste aqui (só comportamento externo via seam, nunca detalhe interno).
- Quais módulos/seams serão testados (as acordadas no Step 2).
- Prior art (testes similares existentes no codebase).
- Fonte independente de verdade por invariante (anti-tautologia: esperado vem de literal known-good / worked example / spec — nunca recomputado com a mesma fórmula do código).
- Mocks só na seam externa, nunca em colaborador interno. Refactoring fora do loop.
- **4 níveis de verificação por slice aplicável (pular nível só com justificativa explícita em Out of Scope):**
  1. **Unit offline na seam:** via Test Double/Fake acordado, 100% offline, cobre regras do `M<n>` e cenários `Given/When/Then` dos invariantes.
  2. **Integração real DB/adapter:** contra banco/adapter reais (bootstrap `db.Open` + migrations), cobre persistência, retries/timeouts e garantias por Porta.
  3. **Contrato de API executável:** schema OpenAPI / JSON Schema / Zod validando request+response REAIS contra o Apêndice B (status, shape, error modes) — resposta fora do contrato reprova.
  4. **Teste de Tela / E2E:** Playwright / `vibetest` com locators semânticos `getByRole` (proibido seletor CSS frágil como alvo primário), cobrindo os estados do Apêndice A (vazio/loading/erro/fallback) e os critérios A11y do Contrato Visual quando houver UI; inclui comparação **print × mockup final aprovado** nos viewports acordados (usar o mockup final do Apêndice A como referência de composição/hierarquia) — divergências são corrigidas ou registram nova aprovação humana.

## 6. Out of Scope

O que está fora, explícito: tudo cortado por Occam + o que fica para depois + não-objetivos por fase (o que F1 deliberadamente não faz).

## 7. Further Notes

Protótipos pendentes (`prototype-needed`), dúvidas residuais, links. Se uma decisão só se resolve runnable, marque aqui em vez de chutar.

## Apêndice A — Telas (T1..Tn)

Para cada tela:
- **Objetivo:** ...
- **Elementos:** ...
- **Ações:** ...
- **Estados:** vazio / loading / erro / fallback Plano B (qual `PORT<n>` serve, o que o celular exibe se a fonte cair).
- **Contrato Visual & Acessibilidade (condicional — obrigatório quando houver UI `T1..Tn`):**
  - Mockup final aprovado por `T<n>` (vindo do discovery): path + SHA-256 em `docs/design/mockups/<T-id>/` + viewports de referência (fonte de composição/hierarquia para o nível 4; protocolo no discovery, não repetir aqui).
  - Tokens semânticos em `:root`: `bg`, `card`, `bg-alt`, `text`, `text-muted`, `border`, `border-strong`, `accent`, `accent-hover`, `accent-active`, `on-accent` (sem cor hardcoded fora dos tokens).
  - Contraste AA normal/hover: proibido `hover:opacity-*` em CTA (hover muda para `accent-hover`/`accent-active` sólido); `border-strong` ≥3:1 em inputs/controles (WCAG 1.4.11).
  - Tema explícito: `color-scheme` travado no escopo da UI (claro/escuro declarado, sem modo ambíguo).
  - Alvo de toque ≥44x44px em controles interativos.
  - Semântica APG: `role="dialog" aria-modal="true"` + focus trap + `inert` quando fechado; `tablist`/`tabpanel` com navegação por setas; `aria-live="polite"` em feedback assíncrono; `focus-visible:ring` em foco por teclado.
  - `prefers-reduced-motion`: desliga/reduz animação e transição.

## Apêndice B — Contratos de dados + interfaces (M1..Mn / PORT1..n)

- Tabelas/campos mínimos que sustentam as stories (tabela ↔ story).
- `M<n>.INTERFACE` referenciada do discovery (não reinventada): métodos/rotas, inputs/outputs, error modes.
- Garantias: idempotência | ordering | retries/timeouts | imutabilidade/snapshot.
- Cada tela que grava ou lê dado tem tabela/campo que a sustenta (checagem mecânica por IDs).

## Handoff devspec → slices (fecho obrigatório)

```markdown
## Handoff devspec → slices
- source: <path da spec> (sha: <...>)
- fases/telas: ...
- stories: ...
- seams: ...
- invariantes: ...
- cortes v1: ...
- front-back: <topologia acordada front↔back por T<n>/M<n>, quando aplicável>
- contratos-api: <rotas/schemas do Apêndice B cobertos pelo nível 3, quando aplicável>
- mockups: <path + SHA-256 do mockup final por T<n> + viewports de referência, quando houver UI>
- design-system: <tokens/tema/regras A11y do Apêndice A, quando houver UI T1..Tn>
```
