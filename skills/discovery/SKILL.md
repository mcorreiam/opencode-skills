---
name: discovery
description: 'Product and architecture discovery via relentless grilling, Occam''s Razor, and Deep Modules to produce README.md, ARQUITETURA.md, and AGENTS.md. Prepares GLOSSARY, decides prototypes, requires human-approved screen mockups (Stitch + design-craft review, HTML fallback) when UI exists, leaves context ready for devspec and slices without clear until end of Phase 3. Use for greenfield discovery or brownfield audit before specs and code (PT: Use para discovery greenfield ou auditoria brownfield gerando README/ARQUITETURA/AGENTS e mockups aprovados por tela quando houver UI).'
license: CC-BY-4.0
metadata:
  author: mcorreiam
  version: 1.5.0
---

# Discovery — Produto, Arquitetura (Occam + Deep Modules) e AGENTS.md

Conduza o discovery completo de um projeto até cristalizar três artefatos sincronizados na raiz do repositório:
1. **`README.md`** — Pedido de Produto, Pilares/Telas e UX (orientados a uma única pergunta-guia).
2. **`ARQUITETURA.md`** — Arquitetura em Alto Nível aplicando **Navalha de Occam** e **Deep Modules** (`codebase-design`), com mapa de fontes, Planos B (fallbacks) e portas prontas de entrega.
3. **`AGENTS.md`** — Guia operacional para agentes escrito com as alavancas de `writing-for-agents` (*context pointers*, *progressive disclosure*, *leading words*, invariantes de domínio e *completion criteria*).

Quando precisar da estrutura detalhada e seção por seção de cada um dos 3 arquivos, leia [`templates.md`](templates.md).

## Princípios Inegociáveis

- **Navalha de Occam (Produto e Arquitetura):** Entre duas formas de resolver o problema, escolha a que exige menos peças móveis, menos processos, menos fontes externas e menos trabalho no cliente. Corte qualquer dado, tela ou scraping que não ajude diretamente na decisão central do usuário.
- **Deep Modules (`codebase-design`):** Poucos módulos profundos (**Interface** minúscula + **Implementação** pesada escondida). Crie **Seams & Adapters** apenas onde houver variação externa real, mantendo o **Plano B (fallback)** dentro do próprio **Adapter**. Garanta **Locality** (*Single Source of Truth*: cada cálculo ou regra tem um único módulo dono).
- **Entrevista Implacável (`grill-with-docs`):** Descubra fatos no ambiente por conta própria; entreviste o usuário em rodadas sobre a **frontier** da árvore de decisões, sempre com recomendação opinativa (`➡️`) aplicando a Navalha de Occam, e capture termos e invariantes de domínio à medida que cristalizam.
- **Escrita para Agentes (`writing-for-agents`):** Proteja o *context load* no `AGENTS.md`. Use *context pointers* com *trigger branches* claros, empurre referência longa para `README.md` e `ARQUITETURA.md`, elimine *no-ops* e escreva regras na forma positiva e determinística.
- **IDs estáveis:** Todo Pilar (`P1..Pn`), Porta (`PORT1..n`), Módulo (`M1..n`), Invariante (`INV1..n`) e Tela (`T1..n`) tem ID estável. Toda menção cruzada usa o ID (`T2 servida por PORT2, produzida por M4, cobre P2`). Auditoria checa órfãos por ID.
- **Handoff por pointer, nunca por colagem:** Fases seguintes recebem *paths* + bloco de handoff, nunca conteúdo colado.

## Steps

### 0. Setup e Higiene de Contexto

- Verifique se o repo passou por `setup-matt-pocock-skills` (tracker em `docs/agents/issue-tracker.md`, labels, layout de `CONTEXT.md`/`docs/adr/`). Se não, rode-o primeiro — `devspec` e `slices` precisam saber onde publicar.
- Regra de janela: `discovery → devspec → slices` acontecem na MESMA janela ininterrupta (sem `clear`/`compact` até a skill 3 publicar). Cada implementação futura começa fresca a partir do ticket. Se aproximar da smart zone (~150k tokens), faça `/compact` apenas em fronteira de fase.
- Para ARTEX-discovery (doc único fora do repo): registre onde mora o doc e decida o tracker antes da Fase 3 (arquivo local vs tracker real), senão `slices` não tem onde publicar.

Done when: tracker conhecido e usuário ciente de que não haverá `clear` até o fim da Fase 3.

### 1. Reconhecimento do Ambiente e Referências

Explore o diretório atual e quaisquer projetos de referência ou homologação mencionados antes de formular perguntas. Levante fatos que o código ou ambiente já respondem: APIs usadas, schemas, fórmulas validadas e armadilhas conhecidas.

- **Ramo *Greenfield* (sem código de aplicação):** mantenha o reconhecimento enxuto, focando apenas no ambiente, restrições e referências fornecidas. Pule fan-out de subagentes.
  - **Intake de Ideia Crua:** Se o projeto ainda é só uma ideia sem código, receba a ideia em 1 parágrafo e inicie direto o Step 2 perguntando Cliente + Dor/Gambiarra atual + Pergunta-Guia. Se a ideia inteira couber em 1 sessão (1 tela/1 script, 1 seam), avise o usuário para pular `devspec`/`slices` e ir direto ao `implement`.
- **Ramo *Brownfield* (com código implementado em `src/`, rotas ou persistência):** carregue sob demanda `codebase-design` (e `DEEPENING.md`) ou `improve-codebase-architecture` para aplicar o vocabulário (*module*, *interface*, *depth*, *seam*, *adapter*, *leverage*, *locality*) e o *deletion test*. Execute varredura factual em 3 frentes, preferencialmente com 3 dispatches paralelos `research`/`explore` (um por frente, read-only) — em aba com grade Herdr montada, esses dispatches vão para os painéis da grade (pesquisador/executores); a tool `subagent` só entra com painel indisponível:
  1. **Deep Modules & *Seam Discipline*:** módulos rasos (*deletion test*), lógica de negócio ou queries SQL vazando nos entrypoints, regras duplicadas entre interfaces (ex.: HTTP vs MCP/CLI), *adapters* contornados (*bypass*) e *seams* abertas na borda sem fechamento na execução.
  2. **Navalha de Occam:** parâmetros validados e descartados, funções *pass-through* sem valor, código morto sem chamadores, fallbacks ausentes em fronteiras externas e violações de *Single Source of Truth*.
  3. **Batimento de *Drift* Documental:** divergências entre `README.md`, contratos internos (`src/**/README.md`), specs (`docs/specs/`), glossário (`GLOSSARY.md`) e ADRs (`docs/adr/`) versus a implementação real.
- **Contrato de delegação (quando usar subagente):** todo dispatch leva OBJECTIVE (1 frase) + CONTEXT (paths/IDs, nunca conteúdo colado) + SCOPE in/out + OUTPUT (tabela `arquivo:linha | achado (1 linha)`, salva em `.scratch/discovery/<frente>.md`, retorno = path + top-5) + DONE WHEN + BUDGET ("se bloquear, devolva perguntas"). Sem contrato escrito, não dispare.

Done when: fatos do ambiente e, em projetos *brownfield*, inventário com arquivo e linha de cada fricção arquitetural (Occam/Deep Modules) e *drift* documental foram levantados sem perguntar ao usuário o que podia ser inspecionado.

### 2. Grilling por Rodadas (Design Tree + Navalha de Occam)

Roda na sessão principal (interativo com o humano — não delegar). Mapeie as decisões em uma **design tree** e conduza a entrevista em **rounds** cobrindo toda a **frontier** atual (questões cujos pré-requisitos já estão decididos). Formate cada questão da rodada assim:

```markdown
❓ **Q1** - **<título curto da decisão>**: <contexto direto + opções claras>

➡️ **Recomendação (Navalha de Occam):** <sua escolha recomendada cortando complexidade acidental e por quê>
```

Fatos do ambiente e do mundo externo são seu trabalho, nunca do usuário:
- **Fato sobre o sistema existente (*Brownfield*):** consulte o código local (`read`/`grep`/`glob`) ou despache subagente `research`/`explore` em background.
- **Fato sobre o mundo externo (*Greenfield* ou melhoria/integração/dependência em *Brownfield*):** sempre que a resposta do usuário citar fontes externas, APIs, limites/preços de provedores, bibliotecas/SDKs, possíveis depreciações do legado ou domínio novo, faça **1–3 buscas rápidas na web entre as rodadas** antes de formular a próxima pergunta (preferindo `tvly` CLI → `trawl_search` top-level → `websearch` / `context7`). Use os dados reais encontrados para embasar as opções e a **`➡️ Recomendação (Navalha de Occam)`** da rodada seguinte. Se a pesquisa for longa, despache `research` em background e NÃO bloqueie o resto da frontier.

Ao longo das rodadas, feche obrigatoriamente estas 7 dimensões:
1. **Pergunta-Guia Única e Pilares do Produto:** Qual é a única pergunta do usuário final que o produto responde? Quais são os pilares/telas essenciais e o que deve ser cortado por ser gordura? Atribua IDs `P1..Pn` / `T1..Tn`.
2. **Fontes de Dados e Planos B (Fallbacks):** De onde vem cada dado essencial e qual é o cálculo interno ou fotografia de contingência se a fonte externa atrasar, zerar ou cair?
3. **Módulos Profundos + Monolito Modular:** Quais são os módulos internos (tipicamente 3 a 4), qual é a responsabilidade única (*Single Source of Truth*) de cada um e qual a ordem de dependência entre eles? Atribua IDs `M1..Mn`. Padrão de arquitetura: **Monolito Modular** — front-end e back-end no mesmo repositório. Isolamento estrito: `M1..Mn` comunicam-se só via `INTERFACE` pública ou eventos internos; proibido import interno cruzado (internals de outro módulo) e proibido FK/join entre tabelas de donos distintos (cada módulo é dono do próprio schema). Defina a topologia front↔back: **A)** SSR/template único (mesmo processo, sem contrato HTTP tipado) ou **B)** SPA/Next no mesmo repo via contrato tipado (tipos compartilhados + `PORT1..n` como boundary). Para cada módulo, capture o bloco `SSOT | INTERFACE | SEAM | GARANTIAS | PLANO B` (ver `templates.md`).
4. **Portas de Entrega para o Cliente:** Quais são os pacotes prontos de leitura que o sistema serve para que o cliente/celular apenas exiba dados mastigados? Atribua IDs `PORT1..n`. Se topologia **B** (SPA/Next), as `PORT1..n` são o contrato tipado front↔back.
5. **Invariantes de Domínio (Gotchas Críticos):** Quais são as regras de negócio inegociáveis, janelas temporais exatas e armadilhas de dados externos que nunca podem ser violadas? Atribua IDs `INV1..n`, sempre com limiar numérico exato e escrita `DEVE/MUST` (nunca `should`). Cada invariante precisa ter fonte independente de verdade (para virar teste sem tautologia).
6. **Gate de Protótipo:** Se alguma questão só se resolve runnable (state model, threshold, UX que precisa ver), NÃO chute: marque como `prototype-needed`, registre em Further Notes e desvie via `handoff → prototype → handoff` antes de cristalizar. Referencie o snippet-decisivo no doc citando a origem.
7. **Glossário vivo:** A cada termo que cristaliza (leading word do domínio), atualize `GLOSSARY.md` (ou seção de termos / `CONTEXT.md`) NA HORA, não no final. Decisão dura de reverter + surpreendente sem contexto + fruto de trade-off real (as 3 juntas) → `docs/adr/NNNN-titulo.md`. Condição tão estrita que zero ADRs é o normal.

- **Subpasso condicional — Direção Visual & UI/UX (só se houver `T1..Tn`; sem UI = N/A):** Antes de cristalizar `README.md` §3/§4, **aprovar o contrato visual** (gate humano): entrevista de UI (≤5 perguntas no subpasso inteiro, só o que o ambiente/DS não responde), **dois candidatos estruturalmente distintos por tela** no **Stitch** via `scripts/stitch_mockup.py` (exit 3 = sem cota/chave → fallback automático avisando o humano em HTML single-file + screenshot Chrome/Playwright), **review `design-craft`** (`Take / Keep / Fix first / Then` olhando o PNG renderizado) com **1 passada de Fix first** objetivos antes de apresentar, escolha humana (`A`, `B`, `mistura A+B` com confirmação do render, ou `rejeição` com novo aval para nova rodada) e **`final.png` aprovado** (fonte visual aprovada) + `contrato.md` (decisões escritas de comportamento, estados, responsividade, animação, tipografia e assets + viewports de referência + reviews + IDs/SHA-256). Precedência: **DS herdado/tokens + grilling > `design-craft` > gerador**. DS herdado **NÃO** substitui mockup. Assets/ícones/ilustrações **nunca** recortados do mockup. Protocolo completo: [`references/visual.md`](references/visual.md).
- **Gatilho condicional produto-agentivo:** Se o discovery identificar executor autônomo de ferramentas (planejador, worker, tool-calls — caso ARTEX), adicione à frontier obrigatoriamente: decision boundary (tabela Ação|Autoridade|Gatilho de escalação), tool & permission inventory (ferramenta|IO|permissão mínima), budgets/thresholds + wrap-up forçado, human override/takeover (steer/pause/cancel), audit trail (`decided_by: human/rule/model/system`), boundary de saída não-confiável (ex.: marcadores `UNTRUSTED_OUTPUT`).
- **Encaminhamento *Brownfield*:** quando o Step 1 encontrar fricções arquiteturais ou *drifts*, inclua na **frontier** da *design tree* uma questão explícita com recomendação opinativa (`➡️`) para o usuário escolher o destino dos achados:
  - **Apenas documentar (*as-is*):** registrar o funcionamento atual nos 3 artefatos raiz.
  - **Documentar + Planejar Refatoração (`/plan` — Reforma In-Place):** consolidar `README.md`, `ARQUITETURA.md` e `AGENTS.md` e gerar um plano paralelo de refatoração em *Deep Modules* + sincronização de docs internos no mesmo repositório (via `Ticket 00 prefactor` + `expand-contract`).
  - **Registrar exceção intencional (ADR):** preservar o desenho atual e documentar a razão em `docs/adr/`.
  - **Rebuild Limpo & Melhorado (Clone & Rebuild):** tratar o repositório existente apenas como **referência/oráculo somente-leitura** (ex.: caso `ARTEX-discovery.md`), podar gordura, permitir ao desenvolvedor injetar melhorias e cortes no grilling, e gerar os artefatos (`README/ARQUITETURA/AGENTS` ou `<PROJETO>-discovery.md`) para construir um sistema novo e limpo em diretório próprio — usando o comportamento validado do legado como *fonte independente de verdade (oráculo)* para os testes das Seams do projeto novo.

Done when: a frontier da design tree está vazia e o usuário confirmou o entendimento compartilhado das 7 dimensões (e do encaminhamento *brownfield*, quando aplicável, + direção visual aprovada, quando houver `T1..Tn`).

### 3. Redigir `README.md` (Pedido de Produto)

Siga a estrutura de [`templates.md#1-readmemd`](templates.md) para criar ou atualizar o `README.md`.
- Destaque o **Objetivo Único** e a **Pergunta-Guia** logo na abertura.
- Descreva cada Pilar/Tela apenas com informações acionáveis que respondem à pergunta-guia, sempre com IDs `P1..n` / `T1..n`.
- Use métricas e indicadores objetivos (ex.: frequência real, selo único de status) em vez de conceitos subjetivos.

Redação sequencial com save+releitura por arquivo (anti-rush): salve `README.md`, releia do disco (não da memória da conversa) antes de passar ao próximo.

Done when: `README.md` está salvo na raiz, cada bloco responde à pergunta-guia, tem ID estável e aponta para `ARQUITETURA.md`.

### 4. Redigir `ARQUITETURA.md` (Navalha de Occam + Deep Modules)

Siga a estrutura de [`templates.md#2-arquiteturamd`](templates.md) para criar ou atualizar o `ARQUITETURA.md` em linguagem clara e de alto nível (sem código bruto):
- Explique a filosofia (**Navalha de Occam** + **Módulos Profundos** com diagrama ASCII da caixa-preta).
- Inclua o **Diagrama Geral em Mermaid** ligando Fontes Externas $\rightarrow$ Módulos Internos + Banco Único $\rightarrow$ Vitrine de Entrega (Portas Prontas) $\rightarrow$ Telas do Cliente, com IDs `M1..n` / `PORT1..n`.
- Monte a tabela **Mapa das Fontes e Planos B** (`O que precisamos saber | De onde vem o dado | Qual é o Plano B`).
- Detalhe cada **Módulo Profundo** com o bloco `SSOT | INTERFACE | SEAM (adapters prod vs test) | GARANTIAS | PLANO B`, deixando explícito quem é o dono único (*Single Source of Truth*) de cada cálculo e onde ocorrem snapshots/freezes imutáveis. Aplique o **Monolito Modular**: front-end e back-end no mesmo repositório; módulos `M1..Mn` só se comunicam via `INTERFACE` ou eventos internos — sem import interno cruzado e sem FK/join entre tabelas de donos distintos.
- Declare a **topologia front↔back** em seção própria: **A)** SSR/template único ou **B)** SPA/Next no mesmo repo via contrato tipado (tipos compartilhados + `PORT1..n` como boundary).
- Desenhe o diagrama das **Portas de Entrega** mapeadas 1:1 com as telas do `README.md` (`T<n> ↔ PORT<n> ↔ M<n> ↔ P<n>`).

Done when: `ARQUITETURA.md` está salvo na raiz, todas as fontes têm Plano B determinístico, cada módulo tem bloco de contrato + responsabilidade única sem sobreposição.

### 5. Redigir `AGENTS.md` (Guia Operacional para Agentes)

Siga a estrutura de [`templates.md#3-agentsmd`](templates.md) aplicando `writing-for-agents`:
- **Context Pointers** no topo com *trigger branches* concisos para `README.md`, `ARQUITETURA.md` e referências externas.
- **Propósito** em 1 parágrafo denso ancorando as *leading words* do domínio.
- **Princípios de Design** (`codebase-design` + Navalha de Occam: Deep Modules, Seams & Adapters reais, Locality & Leverage, injeção explícita e retorno puro).
- **Invariantes de Domínio (Gotchas Críticos)** co-localizados com limiares exatos, usando os mesmos IDs `INV1..n` (sem número órfão).
- **Critérios de Conclusão (Completion Criteria)** verificáveis (testes verdes na Seam sem rede externa, zero segredos no código, documentação sincronizada).

Aplique o checklist de poda: cada linha passa no teste do no-op? pointers têm leading word na frente? algum significado duplicado entre os 3 arquivos?

Done when: `AGENTS.md` está salvo na raiz, enxuto, com IDs `INV1..n` idênticos aos do `ARQUITETURA.md`, sem duplicar tabelas longas dos outros documentos e sem instruções *no-op*.

### 6. Auditoria Cruzada (`README.md` × `ARQUITETURA.md` × `AGENTS.md`)

Faça o batimento linha a linha entre os 3 arquivos. Com subagentes disponíveis, use 2 reviewers paralelos fresh-eyes (sem histórico da redação, read-only): Lente 1 Produto/UX (simetria pilares↔portas + Occam), Lente 2 Arquitetura/Dados (unicidade de regras, SoT, coerência brownfield). Sem subagentes, faça auto-revisão inline citando linha de evidência por item. Retorno dos reviewers = tabela de divergências; o pai aplica os ajustes.

1. **Simetria Pilares $\leftrightarrow$ Portas:** Todo item prometido nas telas do `README.md` (`P<n>`/`T<n>`) possui um módulo produtor (`M<n>`) e uma Porta de Entrega correspondente (`PORT<n>`) no `ARQUITETURA.md`? Zero ID órfão (checagem por grep de IDs).
2. **Corte de Fios Soltos (Occam):** Existe alguma fonte ou metadado citado num diagrama que não tem pipeline/Plano B ou não ajuda na decisão do usuário? Se sim, corte dos dois.
3. **Unicidade de Regras e Limiares:** As janelas temporais, fórmulas e regras dos invariantes (`INV1..n`) são idênticas em `README.md`, `ARQUITETURA.md` e `AGENTS.md` (sem números órfãos)?
4. **Single Source of Truth e Imutabilidade:** Está claro qual módulo calcula cada indicador e como os snapshots evitam perda/sobrescrita de dados históricos?
5. **Coerência *Brownfield* (Contratos Internos e ADRs):** Em projetos com código existente, os 3 artefatos raiz estão coerentes com o estado dos contratos internos (`src/**/README.md`), specs e `docs/adr/`, e os itens encaminhados ao plano paralelo de refatoração (quando escolhido no Step 2) estão explicitamente listados?
6. **Glossário × Docs:** Todo termo usado nas seams/stories futuras existe no glossário com o mesmo sentido? ADRs citados existem em `docs/adr/`?
7. **Prontidão para spec:** As seams candidatas estão nomeadas? Os invariantes têm limiar exato e fonte independente de verdade (para virar teste sem tautologia)?
8. **Cobertura Visual por Tela:** Com `T1..Tn`, cada `T<n>` tem `final.png` aprovado com escolha humana registrada (`A`/`B`/`mistura A+B` confirmada), path resolvível + versionado no git (tracked; `git add` basta, commit só com aval) + SHA-256 conferido em disco + `contrato.md` com decisões escritas (comportamento, estados, responsividade, animação, tipografia, assets), viewports de referência e reviews `Take / Keep / Fix first / Then`? Sem UI = N/A. Tela sem `final.png` aprovado **bloqueia** o discovery. O discovery **NÃO** captura print da implementação nem compara `print da implementação × mockup` (isso é verificação de implementação nas fases seguintes).

Apresente a tabela de cruzamento ao usuário e aplique os ajustes finais nos 3 arquivos.

Done when: os 3 documentos (`README.md`, `ARQUITETURA.md` e `AGENTS.md`) estão 100% sincronizados, sem itens órfãos, sem gordura, com cobertura visual por `T<n>` aprovada (ou N/A sem UI), e aprovados pelo usuário.

### 7. Handoff para `devspec` (novo — fronteira de fase)

Feche com o bloco de entrega para a próxima skill (paths, não conteúdo). Não cole texto dos artefatos.

```markdown
## Handoff discovery → devspec
- source: <paths dos 3 artefatos ou doc único, ex. /home/marco/projects/ARTEX-discovery.md>
- pergunta-guia: <1 frase>
- pilares/telas: P1..Pn / T1..Tn (nomes, 1 linha cada)
- módulos/portas: M1..Mn / PORT1..n (nomes)
- front-back: <A SSR/template único | B SPA/Next via contrato tipado + path dos tipos>
- design-system: <path do DS herdado | path do DS.html gerado | N/A sem UI>
- mockups: <path do final.png + SHA-256 por T<n> (contrato.md na mesma pasta) | N/A sem UI>
- invariantes-âncora: INV1..n (regra curta + limiar)
- glossário/ADRs: <paths>
- tracker: <onde slices vai publicar>
```

Done when: bloco de handoff emitido com ≤25 linhas, zero colagem, campo `mockups` com path + SHA-256 por `T<n>` (ou N/A sem UI), próxima skill (`devspec`) invocável só com o bloco.
