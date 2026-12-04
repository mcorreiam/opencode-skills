# DevSpec — Template canônico 7+2 (referência disclosed)

> Lido sob demanda pela skill `devspec`. Ordem rígida, sem seção extra, sem renomear. pt-BR técnico. Entrada por `path` + `source_sha`, nunca por colagem.

```yaml
---
artifact: devspec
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
- Arquivos que NÃO devem mudar (lista explícita).
- SEM file paths, SEM snippets — EXCEÇÃO: snippet-de-prototype que É a decisão (state machine, reducer, schema, type shape), reduzido e citado com origem.

## 5. Testing Decisions

- O que faz um bom teste aqui (só comportamento externo via seam, nunca detalhe interno).
- Quais módulos/seams serão testados (as acordadas no Step 2).
- Prior art (testes similares existentes no codebase).
- Fonte independente de verdade por invariante (anti-tautologia: esperado vem de literal known-good / worked example / spec — nunca recomputado com a mesma fórmula do código).
- Mocks só na seam externa, nunca em colaborador interno. Refactoring fora do loop.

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
```
