# Templates dos 3 Artefatos de Discovery

Use estes moldes para estruturar `README.md`, `ARQUITETURA.md` e `AGENTS.md` com simetria 1:1 por IDs estáveis (`P`/`T`/`M`/`PORT`/`INV`).

> Convenção v1.5: todo Pilar `P<n>`, Tela `T<n>`, Módulo `M<n>`, Porta `PORT<n>` e Invariante `INV<n>` tem ID estável. Referências cruzadas sempre pelo ID. Auditoria checa órfãos por grep. Padrão: **Monolito Modular** (front+back no mesmo repo, isolamento entre `M1..Mn`, topologia front↔back explícita). Com `T1..Tn`, há Direção Visual aprovada: `final.png` aprovado em `docs/design/mockups/<T-id>/` (path + SHA-256), `contrato.md` (viewports de referência e decisões escritas) e review `design-craft` (Stitch + helper `scripts/stitch_mockup.py`, fallback HTML+Playwright; ver `references/visual.md`); sem UI = N/A.

---

## 1. `README.md` (Pedido de Produto & Experiência do Usuário)

O `README.md` apresenta o produto sem jargão de código, focado 100% no valor entregue ao usuário final e podado pela **Navalha de Occam**.

```markdown
# <Nome do Produto> — Pedido de Produto (<Temporada/Escopo>)

## 1. Visão Geral e Identidade da Marca
- **Nome do Produto e Domínio:** ...
- **Identidade Visual / Posicionamento:** ...
- **Formato:** (ex.: Site Mobile-First e Aplicativo)
- **Objetivo Único do Produto:** ...

Toda informação exibida responde a uma única pergunta do usuário: **"<Pergunta-Guia Única>"**

---

## 2. Estrutura do Produto (Os <N> Pilares)

### P1 — <Nome da Visão/Tela 1> (T1)
1. **<Bloco Acionável 1>:** ... (cobre P1, servido por PORT<n>)
2. **<Bloco Acionável 2>:** ...

### P2 — <Nome da Visão/Tela 2> (T2, pode conter momentos A e B, ex.: Pré e Pós)
...

### P3 — <Nome da Visão/Tela 3> (T3)
...

---

## 3. Experiência do Usuário (Mobile-First & Navegação)
- **Decisão Rápida:** ...
- **Navegação Integrada:** ... (T<n> ↔ PORT<n>)
- **Linguagem Direta:** ... (termos do GLOSSARY.md)
- **Direção Visual (condicional, só com T1..Tn):** tokens semânticos + path do DS herdado/`DS.html` gerado +, por `T<n>`, o **`final.png` aprovado** em `docs/design/mockups/<T-id>/final.png` (path + SHA-256), `contrato.md` na mesma pasta (**viewports de referência** e decisões escritas de comportamento, estados, responsividade, animação, tipografia e assets) (ver `references/visual.md`). Sem UI = N/A (omita esta linha).

---

## 4. Documentação Complementar
- **[Arquitetura em Alto Nível — Como Buscamos, Organizamos e Entregamos os Dados (Monolito + Navalha de Occam)](./ARQUITETURA.md)**
```

### Checklist Occam para o `README.md`
- **Sem metadados decorativos:** Se um dado não altera a decisão do usuário e exige scraping frágil, remova.
- **Matéria-prima $\neq$ Produto final:** Em vez de exibir feeds brutos para o usuário ler e interpretar, entregue o impacto já processado (ex.: *Radar de Impacto* em vez de *Portal de Notícias*).
- **Indicadores determinísticos:** Troque conceitos subjetivos ("disputa aberta") por métricas calculáveis ("Titular em 4/5 jogos") e use **um único selo visual** para o mesmo conceito em todas as telas.

---

## 2. `ARQUITETURA.md` (Navalha de Occam + Deep Modules)

O `ARQUITETURA.md` explica como o sistema funciona de ponta a ponta em linguagem clara, mapeando **Fontes + Planos B**, **Módulos Profundos** e **Portas Prontas de Entrega**.

```markdown
# <Nome do Produto> — Como Buscamos, Organizamos e Entregamos os Dados (Arquitetura em Alto Nível)

## 1. Filosofia do Projeto: Navalha de Occam + Módulos Profundos

### A. Navalha de Occam (Cortar tudo o que é desnecessário)
> *"Diante de duas formas de resolver o mesmo problema, a mais simples — que exige menos peças e menos suposições — deve ser a escolhida."*

- **Um Único Monolito e Banco Único:** ...
- **Zero Retrabalho para o Cliente/Celular:** O sistema já deixa as **<K> portas prontas** para leitura imediata.

### B. Módulos Profundos (*Deep Modules* — `codebase-design`)
```
┌───────────────────────────────────────────┐
│   PORTA DE ENTRADA SIMPLES (Interface)    │  ← 1 pedido simples
├───────────────────────────────────────────┤
│      TRABALHO PESADO ESCONDIDO            │  ← Busca, limpeza, cálculos, IA e Plano B
│           (Implementação)                 │    ficam escondidos aqui dentro.
└───────────────────────────────────────────┘
```
- **Profundidade (*Depth*):** Muito trabalho inteligente atrás de uma Interface pequena.
- **Localidade (*Locality*):** Cada regra de negócio tem um único módulo dono (*Single Source of Truth*).
- **Costuras Reais (*Seams & Adapters*):** Tomadas trocáveis apenas onde há dependência externa real, com Plano B embutido no próprio Adapter. Regra: 1 adapter = seam hipotética (documentar como tal); 2 adapters (prod + test) = seam real.

### C. Monolito Modular (fronteiras + topologia front↔back)
- **Mesmo repositório:** front-end e back-end moram no mesmo repo.
- **Isolamento entre `M1..Mn`:** comunicação só via `INTERFACE` pública ou eventos internos; proibido import interno cruzado; proibido FK/join entre tabelas de donos distintos.
- **Topologia front↔back (escolha A ou B):** **A)** SSR/template único (mesmo processo) ou **B)** SPA/Next no mesmo repo via contrato tipado (tipos compartilhados + `PORT1..n` como boundary).

---

## 2. Diagrama Geral: Das Fontes até a Tela do Usuário

```mermaid
flowchart TB
    subgraph FONTES["1. FONTES EXTERNAS"]
        ...
    end
    subgraph MONOLITO["2. MONOLITO (Tudo em um só lugar)"]
        M1["📥 M1 MÓDULO 1: Coletor Unificado..."]
        M2["🧠 M2 MÓDULO 2: ..."]
        M3["🎯 M3 MÓDULO 3: ..."]
        M4["🔄 M4 MÓDULO 4: ..."]
        DB[("🗄️ BANCO DE DADOS ÚNICO")]
        API_INTERNA["⚡ VITRINE DE ENTREGA (PORT1..PORT<K> Portas Prontas)"]
    end
    subgraph CLIENTE["3. CLIENTE (Site / App)"]
        T1/T2/T3...
    end
```

---

## 3. Como Vamos Conseguir Cada Dado (Mapa das Fontes e Planos B)

| ID | O que precisamos saber | De onde vem o dado | Qual é o Plano B (Navalha de Occam) |
|---|---|---|---|
| ... | ... | ... | ... |

---

## 4. Os <M> Módulos do Monolito (bloco de contrato por módulo)

### M1 — <Nome do Módulo Profundo> (`<paths seed>`)
- **SSOT:** <o único cálculo/regra dono, 1 frase>
- **INTERFACE:** <métodos/rotas expostos, com tipos de input/output + error modes>
- **FRONTEIRA:** <só expõe INTERFACE/eventos; sem import interno cruzado; tabelas próprias, sem FK/join cross-owner>
- **SEAM:** <onde fica a seam externa; quais adapters existem (prod vs test)>
- **GARANTIAS:** <idempotência | ordering | retries/timeouts | imutabilidade/snapshot>
- **PLANO B:** <fallback determinístico dentro do adapter>
- **Congela:** <snapshots/archives imutáveis que este módulo produz>

(repita o bloco para M2..Mn)

---

## 5. Como os Dados Ficam Organizados e Como o Cliente Consome (<K> Portas de Entrega)

(PORT<n> ↔ T<n> ↔ P<n> ↔ M<n> — 1:1, sem órfãos. Topologia: A SSR/template único ou B SPA/Next via contrato tipado.)

```
Postgres único ─┬─ PORT1 ... ────────────▶ T1 (P1)
                ├─ PORT2 ... ────────────▶ T2 (P2)
                └─ PORT<n> ... ───────────▶ T<n> (P<n>)
```

---

## 6. Invariantes de Domínio (IDs canônicos)

- **INV1 <nome>:** <regra MUST com limiar exato> → cobrado em <M<n>/PORT<n>>
- **INV2 ...**

## 7. Handoff discovery → devspec (≤25 linhas, pointers, zero colagem)

- source: <paths>
- pergunta-guia: ...
- P/T/M/PORT/INV: <listas de IDs + nomes>
- front-back: <A SSR/template único | B SPA/Next via contrato tipado + path dos tipos>
- design-system: <path do DS herdado | path do DS.html gerado | N/A sem UI>
- mockups: <path do final.png + SHA-256 por T<n> (contrato.md na mesma pasta) | N/A sem UI>
- tracker: <onde slices vai publicar>
```

> Se o produto contém agente autônomo (planejador/worker/tool-calls), adicione o anexo Agent-PR: decision boundary (Ação|Autoridade|Gatilho), tool inventory (ferramenta|IO|permissão), budgets/wrap-up, takeover (steer/pause/cancel), audit trail (`decided_by`), boundary `UNTRUSTED_OUTPUT`.

---

## 3. `AGENTS.md` (Guia Operacional Escrito com `writing-for-agents`)

O `AGENTS.md` fica sempre carregado no contexto do agente. Deve ser enxuto, denso, positivo e usar **Context Pointers** para evitar *sprawl*.

```markdown
# AGENTS.md — <Nome do Projeto>

Guia operacional para agentes no repositório **<Nome do Projeto>**.

## Context Pointers (leia sob demanda)

- **Escopo de produto, telas (P1..Pn/T1..Tn) ou UX:** leia [`README.md`](./README.md).
- **Fontes de dados, módulos (M1..Mn), planos B (fallbacks) ou portas (PORT1..n):** leia [`ARQUITETURA.md`](./ARQUITETURA.md).
- **Glossário vivo / ADRs:** consulte `GLOSSARY.md` / `docs/adr/` somente para pesquisa.
- **Referência histórica/homologação (se houver):** consulte `<caminho>` somente para pesquisa.
- **Direção Visual/tokens (só com UI):** consulte `<path do DS herdado | DS.html gerado>` para tokens semânticos (`:root`) — omita se N/A.
- **Mockups/contrato visual aprovado (só com UI):** leia `docs/design/mockups/<T-id>/` (`final.png` + SHA-256 por `T<n>` e `contrato.md` com viewports e decisões escritas) — omita se N/A; protocolo de geração em `references/visual.md`.

## Propósito

Entregar um **Monolito** que <resumo em 1 frase das responsabilidades e das K portas prontas>, com um único objetivo: **<objetivo único do produto>**.

## Princípios de Design (`codebase-design` + Navalha de Occam)

- **Navalha de Occam:** Prefira um único processo, um único banco de dados e pacotes prontos de leitura. Resolva com a estrutura que exige menos peças móveis.
- **Monolito Modular:** Front+back no mesmo repo. `M1..Mn` só via `INTERFACE`/eventos — sem import interno cruzado, sem FK/join cross-owner.
- **Deep Modules (Módulos Profundos):** Concentre o trabalho pesado atrás de uma **Interface** pequena por módulo:
  1. **M1 <nome>:** <responsabilidade única + SEAM>.
  2. **M2 <nome>:** <responsabilidade única + SEAM>.
  ...
- **Seams & Adapters reais:** Crie uma **Seam** apenas onde houver variação externa real. Mantenha o fallback dentro do próprio **Adapter**. 1 adapter = hipotética; 2 adapters = real.
- **Locality & Leverage:** Cada regra de negócio vive em um único módulo (**Single Source of Truth**). Testes cruzam a mesma **Interface** pública que os chamadores usam.
- **Injeção explícita e retorno puro:** Passe dependências pela **Interface** e retorne dados estruturados determinísticos.

## Invariantes de Domínio (Gotchas Críticos — mesmos IDs INV1..n do ARQUITETURA.md)

- **INV1 <nome>:** <regra MUST + limiar exato + onde é cobrado>
- **INV2 <nome>:** ...
- **INV3 <nome>:** ...

## Critérios de Conclusão (Completion Criteria)

Antes de encerrar qualquer tarefa neste repositório:
1. **Testes verdes:** Todos os testes da **Interface** do módulo alterado passam sem depender de rede externa (use fixtures/fakes na **Seam**).
2. **Sem segredos no código:** Chaves e URLs sensíveis são lidas exclusivamente de variáveis de ambiente (`.env` listado no `.gitignore`).
3. **Documentação sincronizada:** Qualquer mudança nas portas de entrega, nos módulos ou nas fontes de dados está refletida em [`ARQUITETURA.md`](./ARQUITETURA.md) e, se alterar a experiência do usuário, em [`README.md`](./README.md).
```
