# Protocolo Visual — Mockup-First com Progressive Disclosure

Protocolo detalhado do subpasso condicional **Direção Visual & UI/UX** do Step 2 (`SKILL.md`). Aplique integralmente quando o discovery tiver telas `T1..Tn`; sem UI = **N/A** (não gere mockups, não abra entrevista visual).

**Precedência visual (innegociável):** DS herdado / tokens e componentes do projeto + decisões do grilling **>** julgamento da skill `design-craft` **>** preferências livres do gerador. Nenhuma regra estética genérica sobrescreve o design system do produto sem aprovação humana explícita.

## 1. Gate em uma frase

Com `T1..Tn`, **antes de cristalizar `README.md` §3/§4**, o humano DEVE aprovar o **contrato visual**: `final.png` aprovado por tela (com SHA-256) + decisões escritas de comportamento, estados, responsividade, animação, tipografia e assets + viewports de referência, registrados em `docs/design/mockups/<T-id>/contrato.md`. O mockup final aprovado (`final.png`) é a **fonte visual aprovada**; um Design System herdado fornece tokens/componentes e **NÃO** substitui o mockup.

## 2. Entrevista de UI

Limite total: **≤5 perguntas no subpasso visual inteiro** (não por tela). Pergunte apenas o que o ambiente/DS já carregado não responde; levante o resto por inspeção antes de perguntar.

Cubra, na medida do necessário:
1. Quem usa e em qual dispositivo/contexto (ex.: celular na arquibancada, desktop em casa) → define os **viewports de referência** (ex.: `1440x900` e/ou `390x844`).
2. O que precisa ser visto **de relance** (hierarquia e decisão principal da tela).
3. Clima/estética desejada (referências do nicho, densidade, tom) — ou DS/tokens herdados do repo (`:root`, tema Tailwind, `DESIGN.md`, componentes existentes).
4. O que evitar (anti-referências, ruído, elementos proibidos).
5. Comportamento, estados, animação e responsividade; tipografia/fonte quando não houver DS.

Formato das perguntas: o mesmo das rodadas do Step 2 (`❓ Qn` + `➡️ Recomendação (Navalha de Occam)`). Se a resposta já está no ambiente/DS, não pergunte — registre o fato.

## 3. Dois candidatos por tela

- Para **cada tela** `T<n>` e **cada rodada**, produza **dois candidatos** (`opcao-a`, `opcao-b`) com **conteúdo e viewports equivalentes** (mesma informação, mesmos dados fictícios, mesmos estados visíveis e mesma matriz de viewports nos dois).
- **Realmente diferentes** = pelo menos **2 decisões estruturais distintas** entre layout, hierarquia e navegação (ex.: sidebar + tabela dominante vs. faixa de exceções + lista mestre-detalhe). Trocar só cor, tipografia decorativa ou tokens do DS **não** fecha o requisito.
- Respeite o **DS herdado** quando existir: tokens e componentes aprovados são restrição, não sugestão; os candidatos variam a estrutura de aplicação, não inventam paleta nova.
- **Gerador padrão: Google Stitch** (§4) com review `design-craft` (§5) e gate humano (§6). Se o Stitch estiver sem cota/chave/inacessível, caia automaticamente para o **fallback local HTML + Chrome/Playwright** (§9) com o mesmo review e o mesmo gate.
- Gere mockups **primários no viewport principal** da tela (ex.: `DESKTOP` para painel web; `MOBILE` para app de celular). Viewports secundários entram como decisão escrita de responsividade (ou geração extra só com aval humano se a adaptação for crítica e não óbvia).

## 4. Gerador padrão: Google Stitch (`scripts/stitch_mockup.py`)

Use o helper local `scripts/stitch_mockup.py` (na base da skill `discovery`, ex.: `~/.config/opencode/skills/discovery/scripts/stitch_mockup.py`). Ele fala HTTP direto com o MCP do Stitch usando `API_KEY_STITCH` de `~/.config/segredos/pessoais.env` (ou ambiente), **grava PNG + HTML em disco sem colocar base64 no contexto** e imprime só JSON com paths, `sha256` e IDs. Nunca chame `download_file` cru no contexto do modelo (uma imagem vira ~500 KB de base64 ≈ 140k tokens).

### 4.1 Regras operacionais do helper

- Rode com `python3 <caminho>/stitch_mockup.py <subcomando> ...` e **timeout de shell ≥ 400000 ms** (geração leva ~45–90s; edição ~30–60s).
- Exit codes: `0` ok; **`3` (`fallback_recommended: true`)** = cota/auth/chave do Stitch → **fallback automático §9** avisando o humano; `2` = erro geral → leia `error` e `hint`.
- O helper **não repete automaticamente** chamadas de geração em timeout (evita gastar cota duplicada). Se uma geração falhar sem retornar telas, **não reenvie `generate`/`edit` às cegas**: verifique o projeto ou os `screen_id` já conhecidos e reporte ao humano antes de gastar nova geração.
- Projetos criados por API são `PROJECT_DESIGN` e `list-screens` pode retornar vazio mesmo com telas criadas. **Sempre grave no `contrato.md`, logo após cada chamada, os `screen_id` e `screen_name` retornados pelo helper.**
- `edit` e `variants` retornam **novos** `screen_id` no Stitch. Para a próxima edição daquela linha, use **sempre o último `screen_id`** retornado.

### 4.2 Passo a passo com Stitch

1. **Projeto único por demanda:** crie uma vez e reutilize para todas as `T1..Tn` da demanda (mantém o mesmo design system no projeto):
   ```bash
   python3 ~/.config/opencode/skills/discovery/scripts/stitch_mockup.py create-project --title "<produto> — <feature> (mockups)"
   ```
   Guarde `project_id` e `project_url` (`https://stitch.withgoogle.com/projects/<id>` — visível para o humano abrir no navegador; projetos são criados `PRIVATE`).
2. **DS herdado (quando houver):**
   - Escreva um `DESIGN.md` curto (em `.scratch/` ou junto ao contrato) com tokens hex, fontes, raios, densidade, componentes e anti-referências do DS do projeto e suba com `upload-design-md --project-id <pid> --file <path>`.
   - Repita os tokens essenciais (cores hex, fonte, raio, fundo) **no prompt de texto** de cada geração — prompt explícito é mais confiável que o DS isolado.
   - Após a 1ª geração, o helper devolve `design_system_refs` (ex.: `assets/<id>`). Passe `--design-system <ref>` nas telas seguintes da demanda (inclusive no candidato B: A e B compartilham o DS e divergem na **estrutura**).
3. **Candidato A (`opcao-a`):** `generate` com brief rico e específico:
   ```bash
   python3 ~/.config/opencode/skills/discovery/scripts/stitch_mockup.py generate \
     --project-id <pid> --device DESKTOP \
     --design-system <ref, se houver> \
     --prompt-file <arquivo-do-prompt-A> \
     --out-dir docs/design/mockups/<T-id> --name opcao-a
   ```
   No prompt (escreva em arquivo via `write` e passe `--prompt-file`, evitando escape de shell): nome da tela `T<n>` e objetivo, **viewport CSS alvo** (ex.: "viewport CSS desktop 1440x900" ou "viewport CSS mobile 390x844"), disposição estrutural A, conteúdo realista **fictício em pt-BR** (dados, labels, estados concretos), tokens/DS obrigatórios e anti-referências ("sem eyebrows decorativas em caixa alta", "sem gradientes", etc.).
   - O PNG do Stitch pode sair em escala 2x (ex.: largura 2560px). Isso é nitidez, não viewport: `viewports de referência` no contrato são os **viewports CSS** (ex.: `1440x900`, `390x844`) usados para testar a implementação depois.
4. **Candidato B (`opcao-b`):** precisa diferir em **≥2 decisões estruturais**. Use uma destas duas rotas (escolha conforme o caso):
   - `variants` partindo de A com foco estrito em layout:
     ```bash
     python3 ~/.config/opencode/skills/discovery/scripts/stitch_mockup.py variants \
       --project-id <pid> --screen-ids <screen_id_A> --count 1 \
       --creative-range REIMAGINE --aspects LAYOUT \
       --prompt-file <prompt-das-2+-mudancas-estruturais-e-mesmo-conteudo> \
       --out-dir docs/design/mockups/<T-id> --name opcao-b
     ```
   - ou um novo `generate` com brief estrutural B (mais controle quando A e B divergem radicalmente de navegação/hierarquia). Passe `--design-system <ref>` e o mesmo bloco de tokens do prompt A.
   - **Confira o PNG B depois:** se o Stitch devolveu variação só de cor/tema/espaçamento sem as 2 mudanças estruturais, descarte e use `generate` explícito para B (ou `edit` pedindo a reestruturação) — não apresente pseudo-variação ao humano.
5. Para telas mobile, use `--device MOBILE` e especifique "tela mobile de 390px de largura" no prompt (evita canvas desktop esticado).

## 5. Review `design-craft` e 1 passada de `Fix first` (antes do gate humano)

Cada candidato passa por revisão crítica **antes** de chegar ao humano. O humano recebe mockups já polidos nos pontos objetivos e o relatório da revisão.

1. **Carregue `design-craft`** (skill instalada em `~/.config/opencode/skills/design-craft/`) e leia `references/design-review-rubric.md` e `references/anti-slop-checklist.md` dessa skill.
   - Se `design-craft` não estiver instalada, aplique inline este piso: teste dos 5 segundos; contraste AA (≥4,5:1 texto normal, ≥3:1 texto grande); 1 ação primária clara e hierarquia legível; zero eyebrow decorativo repetitivo e texto miúdo ilegível (<11px); alvos de toque adequados quando mobile/touch; fidelidade estrita ao DS herdado.
2. **Olhe a imagem renderizada de verdade:** abra o `png_path` com `read` (ou `see_image` se o modelo atual não tiver visão; ou subagente com visão). **Proibido** fazer review lendo só o prompt ou o HTML sem ver o PNG.
3. **Emita o relatório por candidato** em pt-BR, neste formato exato (curto e específico, citando evidência do mockup, nunca elogio genérico):
   ```markdown
   #### Mockup <T-id> — Opção A
   **Take**
   <1 frase: o que é, para quem e o que entrega (teste dos 5 segundos).>

   **Keep**
   - <2–4 pontos fortes concretos a preservar>

   **Fix first (os 3 que mais importam)**
   1. **<problema curto>** — <evidência visual no mockup> → <correção concreta compatível com o DS>.
   2. **<...>** — ...
   3. **<...>** — ...   (máximo 3; se houver menos, liste só os reais)

   **Then**
   - <até 4 melhorias opcionais que NÃO serão aplicadas nesta rodada>
   ```
4. **1 passada automática de `Fix first` (só o que é objetivo e compatível com DS):**
   - Selecione dos `Fix first` apenas correções **objetivas de acabamento** (contraste fraco, label/CTA ambíguo, eyebrow redundante, tamanho ilegível, desalinhamento, overflow/corte) que **não** mudem a estrutura do candidato e **não** conflitem com o DS herdado. O que conflitar com o DS ou exigir mudar estrutura fica anotado no relatório como "não aplicado (motivo)".
   - Selecionar **nenhum** item = pule o `edit` (economiza cota).
   - Antes de rodar `edit`, guarde cópia de segurança local do PNG bruto (ex.: `cp opcao-a.png /tmp/<T-id>-a-bruto.png`) para reverter sem gastar cota se a edição degradar a tela.
   - Rode `edit` gravando por cima do `opcao-a` (atualizando `opcao-a.png`, `opcao-a.html` e o `sha256`/`screen_id`):
     ```bash
     python3 ~/.config/opencode/skills/discovery/scripts/stitch_mockup.py edit \
       --project-id <pid> --screen-ids <screen_id_atual_A> \
       --prompt "Aplique apenas estes ajustes pontuais: <lista objetiva>. Mantenha layout, posições, estrutura, paleta, componentes e todos os demais textos e conteúdos exatamente iguais." \
       --out-dir docs/design/mockups/<T-id> --name opcao-a
     ```
   - **Reabra o novo PNG** (`read`/`see_image`). Se a edição quebrou a composição ou não aplicou o pedido de forma pior que o original, restaure o backup (`cp` de volta) — sem nova chamada — e registre a reversão no `contrato.md`.
   - Limite rígido: **no máximo 1 `edit` de Fix first por candidato por rodada**. `Then` **nunca** é aplicado aqui.
5. Repita para o candidato B (e para cada `T<n>`). Guarde no `contrato.md` os relatórios (ou síntese fiel por candidato), o que foi aplicado/revertido, os `screen_id` mais recentes e os SHA-256 atuais de `opcao-a.png` e `opcao-b.png`.

## 6. Gate humano de escolha

- Apresente por `T<n>`:
  - **Paths locais** de `opcao-a.png` e `opcao-b.png` (absolutos, para o humano abrir) e a `project_url` do Stitch (ou informação de fallback local);
  - O relatório **`Take / Keep / Fix first / Then`** de cada candidato, com nota curta do que já foi aplicado na passada `Fix first`;
  - A escolha solicitada: **`A`**, **`B`**, **`mistura A+B`** (especifique quais decisões vêm de cada) ou **`rejeição`** (use `question` quando disponível, uma escolha por tela ou rodada curta de até 3–4 telas).
- **Escolha `A` ou `B`:** copie localmente (`cp opcao-a.png final.png` e `cp opcao-a.html final.html` se existir HTML — ou B) **sem chamar o gerador**. Como o PNG copiado é byte a byte o que você acabou de mostrar (mesmo SHA-256), a escolha humana já aprova `final.png` diretamente. Grave escolha + SHA-256 em `contrato.md`.
- **Escolha `mistura A+B`:** faça **1** `edit` no Stitch (no fallback, editar HTML) partindo de A (ou B) combinando **exatamente** as decisões especificadas pelo humano → salve como `mistura.png`/`mistura.html` (**não** sobrescreva `opcao-a`/`opcao-b`) → **mostre o novo `mistura.png` + SHA-256 e peça confirmação explícita** ("aprova este como `final.png`?"). Só após confirmação copie para `final.png` e grave SHA-256. Nova tentativa de mistura exige aval (consome cota).
- **Escolha `rejeição`:** mantém o Step 2 **aberto**. Uma nova rodada de candidatos consome cota diária do Stitch — exige **novo aval humano explícito** antes de gerar de novo.
- Só após a escolha registrada (e confirmação da mistura, quando houver) **de todas as telas** o contrato visual pode ser fechado.

## 7. Contrato visual (o que precisa estar aprovado e escrito)

O contrato visual completo = **`final.png` aprovado** por tela **+** decisões escritas em `docs/design/mockups/<T-id>/contrato.md`:

1. **Identificação:** `T<n>`, data, gerador usado (`stitch` ou `fallback-html-playwright`), `project_id`/`project_url` e `screen_id` final no Stitch (quando Stitch).
2. **Escolha humana registrada:** `A`, `B` ou `mistura A+B` (com quais decisões vieram de cada) + registro da aprovação do render final.
3. **`sha256` de `final.png`** (hex completo, calculado com `sha256sum` ou retornado pelo helper — confira com `sha256sum docs/design/mockups/<T-id>/final.png`).
4. **Viewports de referência** (ex.: `1440x900`, `390x844` — viewports CSS para implementação e testes nível 4).
5. **Decisões escritas** de:
   - **Comportamento** (interações e fluxos da tela);
   - **Estados** (vazio, carregando, erro, sucesso, parcial/offline se aplicável — o que muda em cada um);
   - **Responsividade** (como o layout se adapta entre os viewports);
   - **Animação** (onde houver e o que é estático, reduced-motion);
   - **Tipografia** (famílias, escala e pesos) e **assets** (lista de ilustrações/ícones/fotografias e paths em `assets/`).
6. **Trilha de design (resumo):** relatórios `Take / Keep / Fix first / Then` de A e B (ou referência compacta a eles), Fix first aplicados/revertidos e itens `Then` deliberadamente deixados fora (para quem implementar não achar que foram esquecidos por acidente, nem implementar `Then` como requisito obrigatório sem entrar na spec — se um `Then` for promovido a requisito, ele entra explicitamente na spec/handoff).

## 8. Armazenamento no repositório alvo

```
docs/design/mockups/<T-id>/
  opcao-a.png           # candidato A pós-Fix first (o que o humano viu)
  opcao-a.html          # HTML de origem, quando houver (Stitch ou fallback)
  opcao-b.png           # candidato B pós-Fix first
  opcao-b.html
  final.png             # mockup final aprovado — SEMPRE PNG (fonte visual aprovada)
  final.html            # HTML correspondente, quando houver (referência auxiliar)
  contrato.md           # registro do contrato visual (§7)
  assets/               # opcional: assets independentes exportados (SVG/PNG etc.)
```

- `final.png` é o arquivo referenciado no handoff e no Apêndice A da spec (path + SHA-256); `contrato.md` mora ao lado.
- `final.html` do Stitch usa Tailwind CDN/estilos próprios: serve como **referência auxiliar** de estrutura, espaçamentos e tokens — **não** é código de produção para copiar cego. A implementação segue stack, componentes e convenções do repositório.
- Arquivos precisam estar **tracked no git** para o discovery fechar (`git add docs/design/mockups` torna tracked sem commit; **não faça `commit`** sem autorização explícita do usuário).
- Se o usuário editar o `final.png` manualmente por fora e pedir para reaproveitar, recalcule o SHA-256 e registre **nova aprovação humana** em `contrato.md` (mudar arquivo sem atualizar SHA-256 torna a referência `stale`).

## 9. Fallback automático sem Stitch (HTML local + screenshot)

Acione quando `stitch_mockup.py` retornar **exit code `3`** (`fallback_recommended: true` — cota diária esgotada, chave inválida/ausente, permissão negada), quando o endpoint do Stitch estiver inacessível de forma persistente, ou se o usuário pedir explicitamente modo local. (Erro `2` de prompt/argumento inválido se corrige corrigindo o argumento, não trocando de gerador às cegas.)

1. **Avise o humano em 1 linha** antes de gerar: "Stitch indisponível/sem cota (`<motivo>`); gerando candidatos locais em HTML + screenshot Chrome/Playwright, mantendo review `design-craft` e gate A/B."
2. **Gere dois HTML single-file** (`opcao-a.html`, `opcao-b.html`) em `docs/design/mockups/<T-id>/`:
   - Autocontidos, abrindo via `file://` **sem build e sem rede obrigatória**: CSS próprio embutido em `<style>` com tokens do DS herdado em `:root` (`--color-*`, `--font-*`, `--radius-*`, espaçamentos); fontes locais do sistema com fallback (`Inter, system-ui, sans-serif`); ícones SVG inline simples. Não dependa de CDN para a tela principal renderizar.
   - Respeitem exatamente a mesma regra de §3 (mesmo conteúdo fictício, viewports equivalentes, ≥2 decisões estruturais distintas, DS herdado como restrição) e o viewport CSS de referência (defina largura/altura coerentes com o viewport alvo no corpo/container para o screenshot sair fiel).
3. **Capture `opcao-a.png` e `opcao-b.png`** nos viewports de referência com Chrome headless local (instalado em `/usr/bin/google-chrome` neste ambiente; fallback `chromium` ou Playwright já instalado):
   ```bash
   google-chrome --headless --disable-gpu --no-sandbox --hide-scrollbars \
     --virtual-time-budget=2000 --window-size=1440,900 \
     --screenshot="$(pwd)/docs/design/mockups/<T-id>/opcao-a.png" \
     "file://$(pwd)/docs/design/mockups/<T-id>/opcao-a.html"
   ```
   Use a largura/altura do viewport primário da tela (`1440,900` desktop, `390,844` mobile etc.). Ajuste `--window-size` também se precisar capturar página inteira (ou use Playwright `full_page=True` quando disponível) — o PNG deve mostrar a tela completa legível para o review.
4. **Mesmo processo de qualidade e aprovação:** rode §5 (`design-craft` olhando os PNGs, relatório `Take / Keep / Fix first / Then` e **1 passada de ajuste dos Fix first direto no HTML + re-screenshot**, sem custo de cota externa), §6 (gate humano A/B/mistura/rejeição — em `mistura A+B` edite o HTML combinando as decisões, gere `mistura.png` e peça confirmação antes de `final.png`) e §7/§8 (`final.png`, `final.html` = cópia do HTML aprovado, `contrato.md` com `gerador: fallback-html-playwright`, SHA-256 e viewports).

## 10. Assets independentes

Ilustrações, ícones, fotografias e demais assets usados na implementação DEVEM existir como **arquivos próprios** (SVG/PNG etc.) referenciados pelo projeto (em `docs/design/mockups/<T-id>/assets/` ou diretório de assets indicado em `contrato.md`). É **proibido recortar** ilustração, ícone ou asset de dentro do mockup (PNG/screenshot dos candidatos ou do final) para reaproveitar na implementação.

## 11. Privacidade, cota e edição manual no Stitch

- **Privacidade:** prompts e `DESIGN.md` enviados ao Stitch vão para a nuvem do Google. Use **somente dados fictícios realistas em pt-BR**. Nunca envie PII real, nomes/CNPJs/dados de clientes reais, credenciais, segredos, tokens ou trechos confidenciais. O helper lê a chave do cofre e nunca imprime chave nem base64.
- **Cota e custo:** o Stitch é gratuito em beta com limite diário por conta (referência pública ~400 créditos/dia, reset `00:00 UTC` = **21h em Brasília**, sujeito a mudança pelo Google). Uma tela com 2 candidatos + 1 passada de Fix first usa ~4 operações de geração/edição (~2–5 min no total). Limitado a 2 candidatos por `T<n>` por rodada e 1 passada de Fix first; rodadas extras só com aval humano.
- **Edição manual do humano no Stitch:** o humano pode abrir `project_url` em `https://stitch.withgoogle.com`, editar a tela no canvas web e pedir "puxa a tela `<screen_id>` do Stitch". Rode:
  ```bash
  python3 ~/.config/opencode/skills/discovery/scripts/stitch_mockup.py pull \
    --project-id <pid> --screen-id <screen_id_atualizado> \
    --out docs/design/mockups/<T-id>/puxado-do-stitch.png
  ```
  Mostre o `puxado-do-stitch.png` ao humano e peça confirmação explícita. Só após confirmação copie para `final.png` (e HTML via `pull --html-out` quando existir), atualize `sha256`, `screen_id` e a aprovação em `contrato.md` — **nunca** substitua o `final.png` aprovado silenciosamente (o SHA-256 do handoff/spec invalidaria a referência sem aviso).

## 12. Fora de escopo do discovery

O discovery **não** captura screenshot da implementação do produto nem faz comparação `print da implementação × mockup` — isso é verificação de implementação nas fases seguintes (`implement`/`implement-spec`/`qa`/`slices`). Aqui só se produz, revisa (`design-craft`) e aprova a **fonte visual** (`final.png` + `contrato.md`) e a convenção de armazenamento/SHA-256.
