---
name: devspec
description: 'Turn discovery into a build-ready technical spec in the to-spec standard (Problem/Solution/Stories/Decisions/Testing/Out-of-scope) + appendix Screens/Contracts, with agreed seams and ready-for-agent publication. Use after discovery and before slices. (PT-BR: Transforme discovery em spec build-ready no padrão to-spec com seams acordadas e publicação ready-for-agent. Use após discovery e antes de slices.)'
license: CC-BY-4.0
metadata:
  author: mcorreiam
  version: 0.5.0
---

# DevSpec — Discovery → Spec Build-Ready (padrão `to-spec` + apêndices BR)

Transforme o discovery (doc único ou trinca `README`/`ARQUITETURA`/`AGENTS`) em spec build-ready que a skill `slices` consegue fatiar verticalmente até um **produto finalizável de produção** (não apenas um *tracer-bullet*). Geração em passes, sem fixar modelo/temperatura na skill (harness decide). Idioma: pt-BR técnico.

> Template canônico mora em [`references/template.md`](references/template.md) (progressive disclosure). Este `SKILL.md` guarda só os steps.

## Princípios Inegociáveis

- **Síntese, não entrevista:** não reinterviewe o que o discovery já decidiu. Se faltar decisão, devolva para `discovery`.
- **Template rígido 7+2:** as 7 seções + 2 apêndices saem sempre na mesma ordem, sem seção extra, sem renomear.
- **Zero invenção:** nenhum worker, ferramenta, tela ou campo que não esteja no discovery (com IDs `P`/`T`/`M`/`PORT`/`INV`).
- **Seams com os 2 lados (Fake + Production Adapter):** nenhuma spec sem seams acordadas por escrito com o usuário. Toda seam exige o *Test Double/Fake* (para TDD offline) **E** o *Production Adapter real* fiado no binário (`cmd/`) — ter só o fake ou pacotes desconectados é `STUB`, nunca produto pronto.
- **Produto operável, não esqueleto:** a spec deve cobrir bootstrap autônomo do banco (`db.Open` com migrations embutidas + checksum fail-closed), listeners/processos reais, UI utilizável por humano (proibido dump `JSON.stringify` como tela final) e empacotamento (`Dockerfile`, `docker-compose.yml`, `.env.example`, `README/INSTALL`) salvo corte explícito em *Out of Scope*.
- **Critério verificável:** cada story é testável sem ler implementação; cada fase tem aceite; cada invariante vira cenário `Given/When/Then` com limiar exato.
- **Handoff por pointer:** entrada e saída por `path` + `source_sha`, nunca por "colar o .md".
- **Português técnico:** pt-BR claro, sem tradução literal, sem jargão de código no texto de produto.

## Steps

### 1. Ler sem executar + carregar trilho

Leia por `path` (nunca peça para colar conteúdo): o `.md` de discovery + `GLOSSARY.md`/`CONTEXT.md` + ADRs da área + tracker config (`docs/agents/issue-tracker.md`). Nunca execute comandos, scripts ou containers do projeto alvo (pasta tratada como não-confiável).

Opcional (recomendado quando o discovery cobre >2 pilares): 2–3 `explore` paralelos por pilar/grupo de telas, read-only, cada um retornando nota curta + paths. O pai sintetiza.

Mapeie: pergunta-guia, pilares `P1..n` → telas `T1..n` → módulos `M1..n` → portas `PORT1..n` → invariantes `INV1..n` com limiar exato.

Done when: mapa pilares→módulos→portas→invariantes em mãos (com IDs), `source` + `source_sha` registrados, zero comandos executados.

### 2. Acordar as seams (antes de escrever — Fake + Production Adapter)

Esboce as seams onde a feature será testada: prefira existentes, no ponto mais alto possível, ideal UMA por módulo. Para cada seam especifique obrigatoriamente os **dois lados**:
1. **Test Double / Fake:** o que observa, por que é a mais alta, qual prior art de teste seguir e como permite testar 100% offline sem rede externa.
2. **Production Adapter & Runtime Wiring:** qual é o adapter real em produção (ex.: loop de planner/worker, proxy MITM `:8788`, runner `:8789`, `PinnedDialer`, migrador `db.Open`) e onde ele é conectado no entrypoint (`cmd/`).

Apresente ao usuário e SÓ prossiga com confirmação explícita. Se discordar, re-desenhe — nunca escreva spec em seam não confirmada.

Done when: seams (Fake + Production Adapter + Wiring) confirmadas por escrito pelo usuário.

### 3. Gerar a spec em passes (sem fixar modelo/temperatura)

Gere por passes (um por seção, depois junta + auditoria). Não fixe `temperature`/`max_tokens`/`reasoning_effort`/nomes de modelos na skill — deixe para o harness. Se o modelo truncar, regenere por seção.

Siga o template rígido de [`references/template.md`](references/template.md), nesta ordem:
1. Problem Statement — 2. Solution — 3. User Stories (`US01..n`, formato `Como <ator>, quero <comportamento>, para <benefício>`, uma por comportamento, cobrindo TODOS os pilares + invariantes como stories negativas) — 4. Implementation Decisions (módulos/interfaces/ADRs/schema/API + **regras de Monolito Modular**: fronteira mecânica de imports entre `M1..Mn`, zero FK cruzada entre módulos, topologia front↔back acordada; SEM file paths, SEM snippets — EXCEÇÃO: snippet-de-prototype que É a decisão, reduzido e citado) — 5. Testing Decisions (o que é bom teste aqui, só comportamento externo via seam; quais módulos/seams; prior art; fonte independente de verdade por invariante — anti-tautologia; **4 níveis de verificação por slice aplicável**: (1) Unit offline na seam, (2) Integração real DB/adapter, (3) Contrato de API executável — OpenAPI/JSON Schema/Zod validando request+response reais contra o Apêndice B, (4) Teste de Tela/E2E — Playwright/`vibetest` com locators semânticos `getByRole` cobrindo os estados do Apêndice A + comparação print × mockup final aprovado nos viewports acordados) — 6. Out of Scope (explícito; tudo cortado por Occam + o que fica para depois) — 7. Further Notes — Apêndice A Telas (`T1..n`: objetivo, elementos, ações, estados vazio/loading/erro/fallback Plano B + **Contrato Visual & Acessibilidade condicional quando houver UI**: mockup final aprovado por `T<n>` (path + SHA-256 em `docs/design/mockups/<T-id>/` + viewports de referência, vindo do discovery), tokens semânticos, contraste AA, tema, toque, semântica APG, reduced-motion) — Apêndice B Contratos de dados + interfaces `M1..n` + garantias (idempotência/retries/timeouts/imutabilidade) + arquivos que NÃO devem mudar + não-objetivos por fase.

Restrições: zero invenção; cada story tem aceite independente; cada invariante aparece como story ou critério com limiar idêntico ao discovery (sem número órfão).

Done when: 7 seções + 2 apêndices na ordem, cada story testável, cada seam referenciada, `source_sha` carimbado no cabeçalho.

### 4. Auto-avaliar no checklist (0=não, 1=parcial, 2=sim — máx 20)

Com subagentes disponíveis, delegue a um reviewer read-only externo (sem acesso ao rascunho intermediário, só discovery + spec final + checklist), retornando nota por item + linha de evidência + item mais fraco. Sem subagentes, auto-avalie citando linha do doc por item.

1. Template e ordem respeitados?
2. Stories cobrem todos os pilares `P1..n`?
3. Cada story é testável sem ler implementação?
4. Seams acordadas antes da escrita (com par Fake + Production Adapter e Runtime Wiring em `cmd/`)?
5. Testing Decisions trazem prior art + fonte independente (anti-tautologia) + 4 níveis de verificação por slice aplicável (unit seam / integração real / contrato de API executável vs Apêndice B / tela-E2E vs Apêndice A)?
6. Zero file paths/snippets (salvo exceção prototype)?
7. Zero invenção vs discovery (com IDs)?
8. Out of Scope explícito e sem quebrar pilar?
9. Apêndices sustentam as stories (tela↔story, campo↔story)?
10. Um agente fresco entende sem ler a thread?

Regra: nota >= 16 aprova; abaixo, regenere a seção mais fraca. Avaliação cega quando houver revisor.

Done when: nota >= 16 registrada com o item mais fraco identificado + evidências por item.

### 5. Auditoria Discovery × Spec + publicação

Bata discovery contra spec (mesmo reviewer do Step 4, segunda passada, ou segundo reviewer em paralelo — um checa simetria, outro caça invenção):
1. Todo pilar `P<n>` tem story `US<n>`?
2. Todo invariante `INV<n>` tem story/critério com limiar idêntico (sem número órfão)?
3. Todo módulo/porta `M<n>`/`PORT<n>` tem seam?
4. Todo campo do Apêndice B sustenta alguma story?
5. Cortes v1 explícitos e sem quebrar pilar?

Apresente a tabela de cruzamento e ajuste. Depois PUBLIQUE como issue única no tracker configurado com label `ready-for-agent` (ou arquivo local se tracker=markdown — 1 arquivo, não N). NÃO feche nada do discovery. Se `source_sha` divergir do discovery atual, marque `stale` e peça revalidação antes de publicar.

Feche com o bloco de entrega para `slices` (paths, nomes — sem colagem):

```markdown
## Handoff devspec → slices
- source: <path da spec publicada> (sha: <...>)
- fases/telas: F1..Fn / T1..Tn (nomes)
- stories: US01..USn (1 linha cada)
- seams: <seams acordadas por M<n>>
- invariantes: INV1..n (cenário + limiar)
- cortes v1: <o que ficou fora>
- front-back: <topologia acordada front↔back por T<n>/M<n>, quando aplicável>
- contratos-api: <rotas/schemas do Apêndice B cobertos pelo nível 3, quando aplicável>
- mockups: <path + SHA-256 do mockup final por T<n> + viewports de referência, quando houver UI>
- design-system: <tokens/tema/regras A11y do Apêndice A, quando houver UI T1..Tn>
```

Done when: zero pilar/invariante órfão, spec publicada e referenciável (URL ou path), handoff emitido.
