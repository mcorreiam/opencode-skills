# Protocolo Visual — Mockup-First com Progressive Disclosure

Protocolo detalhado do subpasso condicional **Direção Visual & UI/UX** do Step 2 (`SKILL.md`). Aplique integralmente quando o discovery tiver telas `T1..Tn`; sem UI = **N/A** (não gere mockups, não abra entrevista visual).

## 1. Gate em uma frase

Com `T1..Tn`, **antes de cristalizar `README.md` §3/§4**, o humano DEVE aprovar o **contrato visual**: mockup final aprovado por tela + decisões escritas de comportamento, estados, responsividade, animação, tipografia e assets + viewports de referência definidos. O mockup final aprovado é a **fonte visual aprovada**; um Design System herdado fornece tokens/componentes e **NÃO** substitui o mockup.

## 2. Entrevista de UI

Limite total: **≤5 perguntas no subpasso visual inteiro** (não por tela). Pergunte apenas o que o ambiente/DS já carregado não responde; levante o resto por inspeção antes de perguntar.

Cubra, na medida do necessário:
1. Quem usa e em qual dispositivo/contexto (ex.: celular na arquibancada, desktop em casa).
2. O que precisa ser visto **de relance** (hierarquia e decisão principal da tela).
3. Clima/estética desejada (referências do nicho, densidade, tom).
4. O que evitar (anti-referências, ruído, elementos proibidos).
5. Comportamento, estados, animação e responsividade; tipografia/fonte quando não houver DS.

Formato das perguntas: o mesmo das rodadas do Step 2 (`❓ Qn` + `➡️ Recomendação (Navalha de Occam)`). Se a resposta já está no ambiente/DS, não pergunte — registre o fato.

## 3. Dois candidatos por tela

- Para **cada tela** `T<n>` e **cada rodada**, produza **dois candidatos** (`opcao-a`, `opcao-b`) com **conteúdo e viewports equivalentes** (mesma informação, mesmos estados e mesma matriz de viewports nos dois).
- **Realmente diferentes** = pelo menos **2 decisões estruturais distintas** entre layout, hierarquia e navegação. Trocar só cor, tipografia decorativa ou tokens do DS **não** fecha o requisito.
- Respeite o **DS herdado** quando existir: tokens e componentes aprovados são restrição, não sugestão; os candidatos variam a estrutura de aplicação, não inventam paleta nova.
- Candidatos são produzidos por gerador de imagem **ou**, na ausência de gerador, em **fallback revisável** (HTML, SVG ou wireframe) — ver §7.

## 4. Gate humano de escolha

- Registre a escolha do humano **por tela**: `A`, `B`, `mistura A+B` (especifique quais decisões vieram de cada) ou `rejeição`.
- **Rejeição** mantém o Step 2 **aberto**; uma nova rodada de candidatos gerada com ferramenta externa/paga exige **novo aval humano** antes de consumir custo.
- Só após a escolha registrada todas as telas o contrato visual pode ser fechado.

## 5. Contrato visual (o que precisa estar aprovado)

O contrato visual completo = **mockup final aprovado** por tela **+** decisões escritas de:
- **Comportamento** (interações e fluxos da tela);
- **Estados** (vazio, carregando, erro, sucesso, parcial/offline se aplicável);
- **Responsividade** (como o layout se adapta);
- **Animação** (onde houver e o que é estático);
- **Tipografia** (famílias, escala e pesos) e **assets** (lista de ilustrações/ícones/fotografias);
- **Viewports de referência** definidos (ex.: mobile e desktop usados como base de criação).

As decisões escritas podem acompanhar os mockups em uma única prancha/registro por tela (não é obrigatório dobrar gerações para documentá-las).

## 6. Armazenamento no repositório alvo

Convenção de paths (o detalhe do bloco de handoff pertence à fase seguinte):

```
docs/design/mockups/<T-id>/
  opcao-a.(png|html|svg)
  opcao-b.(png|html|svg)
  final.(png|html|svg)      # mockup final aprovado
```

- Guarde cada candidato e o final conforme o formato produzido (PNG para imagem gerada, HTML/SVG/wireframe no fallback).
- Registre no handoff/registro de design o **path do mockup final + SHA-256** (do arquivo final) por tela, para rastreabilidade da fonte visual aprovada.
- Assets independentes (ver §8) ficam como arquivos próprios ao lado ou em diretório de assets indicado no registro.

## 7. Fallback sem gerador de imagem

Sem gerador disponível, produza os dois candidatos como artefatos **revisáveis** em **HTML, SVG ou wireframe** (single-file, abrindo no navegador sem build). Mantenha integralmente:
- a escolha humana (A/B/mistura/rejeição) por tela;
- a cobertura de todas as `T1..Tn`;
- a diferença estrutural mínima entre candidatos;
- o contrato visual escrito e os viewports de referência.

Um DS herdado **não** substitui o mockup nem dispensa o gate de escolha.

## 8. Assets independentes

Ilustrações, ícones, fotografias e demais assets usados no mockup DEVEM ser gerados/exportados como **arquivos próprios** (SVG/PNG etc.) referenciados pelo mockup. É **proibido recortar** ilustração, ícone ou asset de dentro do mockup (nem dos candidatos) para reaproveitar na implementação.

## 9. Geradores de imagem: custo, privacidade e tool-agnostic

- Especifique **resolução legível para texto** (mockups com texto não podem sair borrados/ilegíveis).
- Considere **quota e custo** do gerador: limite o número de gerações (2 candidatos por tela por rodada), peça aval humano antes de rodadas extras pagas e prefira gerar candidatos em lote/estrutura equivalente.
- **Privacidade:** alerte o humano para **não enviar material confidencial** (dados de cliente, credenciais, segredos, PII) a playgrounds/geradores públicos; use apenas conteúdo do produto que possa ser exposto ao provedor.
- A skill é **tool-agnostic**: descreva o protocolo sem prescrever provedor ou modelo específico de geração de imagem.

## 10. Fora de escopo do discovery

O discovery **não** captura screenshot da implementação nem faz comparação `print × mockup` — isso é verificação de implementação nas fases seguintes. Aqui só se produz e aprova a fonte visual (mockups + contrato) e a convenção de armazenamento/hash.
