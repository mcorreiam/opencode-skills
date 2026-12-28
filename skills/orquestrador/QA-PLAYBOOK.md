# QA Playbook (referência do agente QA)

Leitura sob demanda do perfil `qa`. O perfil define o ciclo e os limites; aqui ficam os critérios para transformar uma entrega em veredito confiável e barato.

## 1. Oráculo antes do teste

Sem oráculo não há teste, só clique. Antes de rodar, escreva em uma linha o comportamento observável que separa PASS de FAIL, derivado do brief/spec/contrato — não da implementação atual.

- Bom oráculo: “submeter o formulário válido cria 1 registro e mostra confirmação com o nome”; “GET /api/x sem token responde 401 e não cria recurso”.
- Oráculo fraco: “funciona”, “não dá erro”, “o teste passa”, “renderiza o componente”.
- Verifique a **ausência** do efeito colateral também: nenhum registro duplicado, nenhum evento de analytics indevido, nenhum 500 no console.
- Quando brief e código divergirem sobre o esperado, o brief/spec manda; divergência não resolvida volta ao Orquestrador como pergunta, não vira suposição.

## 2. Escolher a camada mais barata

Da mais rápida/estável para a mais custosa; pare assim que a camada escolhida consegue falsificar o oráculo.

| Camada | Usar para | Como |
|---|---|---|
| Testes do repo | lógica pura, validação, parsing, regra de negócio, contrato de módulo | comando exato do brief (ex.: `pnpm test`, `pytest -q`, `go test ./...`) |
| Contrato/API | rota, status, schema, auth, idempotência, erro, webhook | `curl`/cliente HTTP com payload e seed controlados; comparar status + corpo + efeito no banco/arquivo |
| UI viva (`vibetest`) | fluxo do usuário, formulário, navegação, estados de tela, UX/acessibilidade | skill `vibetest`: `test list --covered`, plano com `assertion` observável, `test run`, `ux-audit` 1920x1080 + 390x844 |
| Auditoria ampla (`vibetest-server`) | varredura de URL em 6 análises (`functional`, `ux_flow`, `ui_visual`, `accessibility`, `performance`, `security`) | skill `vibetest-server`: REST `/api/audits` ou MCP, ler `findings`/`report.md`, `case_run` para reproduzir |

- Reproduzir falha de CI localmente (gate backend): `/home/marco/projects/fretes/scripts/repro-ci-backend.sh` (`--only "tests/... -k expr"` para um teste).
- Rode primeiro a cobertura existente e leia o resultado; só então decida criar/ajustar caso.
- Uma mesma falha pode aparecer em camadas diferentes; reporte uma vez com a evidência mais forte, citando IDs correlatos.
- Teste o que o app controla. Terceiros/CDNs/SSO externo entram por rota mockada ou ambiente de teste; não transforme indisponibilidade externa em bug do app.

## 3. Matriz mínima de casos por risco

Para cada comportamento alterado, cubra o que se aplica (não preencha tabela por obrigação; escolha pelo risco):

1. **Caminho felizes principal** com dados realistas e únicos.
2. **Limites e equivalência:** vazio, mínimo, máximo, um acima/abaixo do limite, formato inválido, duplicado, caracteres especiais/unicode, tamanho grande.
3. **Estados de tela/API:** vazio, carregando, erro do servidor, timeout/offline, fallback, permissão negada, sessão expirada.
4. **Autorização/isolamento:** sem login, papel errado, outro tenant/usuário, recurso de outro dono, acesso direto a URL/ID.
5. **Efeitos colaterais:** idempotência em retry/duplo clique, ordem de chegada, persistência após recarregar, notificação/analytics disparado uma vez.
6. **Experiência:** mobile 390x844, desktop 1920x1080, teclado/foco, contraste, alvo de toque, overflow, console sem erro, requisições sem 4xx/5xx inesperado.
7. **Segurança cabeçalhos/entrada:** quando a fatia tocar auth, pagamento, webhook ou parsing externo, inclua o caso negativo de entrada e verifique que segredo/PII não vaza na resposta, log ou relatório.

**Dados:** use seed/fixture/namespace próprio e limpe o que criou; nunca dependa de dados de outro teste nem de estado acumulado. Descubra o comando de subida/seed no repositório em vez de inventar URL ou banco.

## 4. Regras de UI viva

- **Localizador semântico primeiro:** `getByRole`, `getByLabel`, `getByPlaceholder`, `getByText`, `data-testid`; CSS/XPath estrutural e `:nth-child` são último recurso e não ficam como alvo primário.
- **Espera por condição, não por relógio:** use asserções auto-retry/web-first (`expect(...).toBeVisible()`, `toHaveURL`, `toHaveText`); `sleep` fixo é proibido como sincronização.
- **Isolamento:** cada caso começa em contexto limpo (storage/cookies/dados próprios); autenticação compartilhada só via storage state do projeto.
- **Evidência viva:** capture screenshot no momento da falha, URL atual, texto/estado do elemento, erros de console e requisições falhas.
- **UX audit:** rode desktop e mobile; “first fold” precisa explicar a proposta sem jargão interno/porta/DB, CTA principal não pode cair em login silencioso e não pode haver overflow horizontal em 390px.
- **Comparação `print × mockup` (quando o brief trouxer `Mockup aprovado`):**
  - Capture screenshot da tela implementada nos **viewports CSS de referência** do brief (ex.: `1440x900` e/ou `390x844`) usando Playwright/`vibetest` com espera por condição (sem `sleep` fixo), cobrindo também os estados exigidos no `contrato.md`/spec quando o brief pedir (vazio, loading, erro etc.).
  - Abra **os dois** com `read` (ou `see_image` se o seu modelo não tiver visão): o `final.png` do brief (fonte aprovada — se o SHA-256 do arquivo em disco divergir do informado no brief/handoff, reporte como referência `stale`/divergente ao Orquestrador em vez de escolher um) e o print capturado.
  - Compare **composição, hierarquia, presença/ausência de blocos e CTA principal, proporção/posicionamento relativo, densidade e estados** — **não** faça pixel-diff rígido como oráculo único (renderização de fonte/ícone e antialiasing variam, e o PNG do Stitch pode estar em escala 2x).
  - Divergência relevante sem mudança de escopo aprovada no brief → achado visual reproduzível com paths dos dois PNGs, esperado × obtido e executor sugerido (`exec-3` por padrão); se a divergência foi decidida e aprovada pelo usuário depois do mockup, ela só deixa de ser falha com nova aprovação registrada (referência atualizada com novo SHA-256).
- **Sessão quebrada:** se todos os casos falham em cascata a partir da home/login, confirme primeiro se o login/seed funcionou; falha de sessão é `TEST_FAIL`/ambiente até prova em contrário.

## 5. Flaky, TEST_FAIL e APP_FAIL

- **APP_FAIL:** o mesmo oráculo falha de forma reproduzível em execução isolada (segunda passada), com dados controlados.
- **TEST_FAIL:** o teste/fixture/ambiente está errado (seletor obsoleto, seed ausente, servidor não subiu, dependência externa fora, login falhou). Corrija o teste/ambiente dentro do seu escopo ou devolva `BLOQUEADO`; não trate como bug do app.
- **FLAKY:** passa em uma execução e falha em outra sem mudança de código, depende de ordem/tempo/rede/paralelismo ou só passa no retry (`passed_on_retry`). Meça: repita em contexto isolado ou use `vibetest test flaky <id> -n 5`. Reporte como flaky com taxa/condição; não conte como PASS limpo e não “conserte” afrouxando a asserção.
- **Segunda passada (antifalso-positivo):** antes de reportar `FAIL`, (1) confira o oráculo contra brief/spec, (2) reproduza em estado limpo/contexto novo, (3) descarte ambiente/dados/terceiro/flaky, (4) anexe a evidência mínima. Falha suspeita sem confirmação vira `BLOQUEADO` ou “suspeita com confiança/evidência”, nunca `FAIL` fechado.

## 6. BRT — teste de reprodução de bug

Para todo `APP_FAIL` que toca código testável, entregue o menor teste que **falha hoje e passa com a correção** (Bug Reproduction Test):

- 1 comportamento, 1 oráculo, passos mínimos; dados inline/fixture pequena.
- Nome descreve o comportamento violado (ex.: `rejects duplicate invoice number with 409`), não o número do ticket.
- Vive em diretório permitido do repo; segue o runner e o padrão existentes; rápido e determinístico.
- Não mocke o ponto do defeito nem relaxe a asserção para caber no estado atual.
- Se for bug só visual/UX sem asserção programática viável, o BRT vira plano `vibetest` mínimo + screenshot/trace e passos numerados de reprodução.
- O executor dono recebe o BRT junto com a falha; depois da correção, o QA reexecuta exatamente esse teste.

## 7. Severidade e pacote de evidência

- **blocker:** perda/corrupção de dados, falha de auth/permissão/pagamento, fluxo principal impossível.
- **major:** funcionalidade quebrada ou resultado errado sem contorno razoável; erro 5xx recorrente; regressão de contrato; divergência do mockup aprovado que quebra a hierarquia/decisão principal da tela, oculta CTA/conteúdo essencial ou omite estado obrigatório.
- **minor:** validação/estado vazio/UX/visual/acessibilidade/performance degradada com contorno; diferença cosmética visual em relação ao mockup que não altera hierarquia nem fluxo.
- **info:** observação ou risco potencial sem falha observável.

Todo relatório de `FAIL` leva: comando exato + exit code; ID do teste/auditoria/finding; **esperado × obtido**; passos mínimos; `arquivo:linha`; log/HTTP/console relevante; caminho de screenshot/trace quando houver; executor sugerido e se é `APP_FAIL`/`FLAKY`. Redija segredos (`VIBETEST_TOKEN`, `OPENROUTER_API_KEY`, Authorization, cookies, senhas) e PII antes de anexar qualquer saída.

## 8. Condições de parada

- **PASS:** oráculo executado verde em execução confiável (sem flaky mascarado), com evidência anexada.
- **FAIL:** falha confirmada na segunda passada + BRT/repro mínimo + evidência + executor sugerido.
- **BLOQUEADO:** falta oráculo, acesso, credencial/seed, serviço ou autorização; devolva a pergunta exata e o que já foi tentado em uma linha.
- **Produção/destrutivo:** pare e peça autorização explícita no brief antes de qualquer escrita, mutação, pentest ativo ou promoção que altere ambiente real.

## 9. Revisão de código (`code-review` sob demanda)

Quando o brief pedir revisão de código em vez de validação de comportamento, o QA atua **read-only**: não edita código de produto nem testes; apenas reporta achados ao Orquestrador.

1. **Fixed point:** use o commit/branch/tag do brief; se faltar, pergunte. Confirme que resolve (`git rev-parse <fixed>`) e que o diff não é vazio (`git diff --merge-base <fixed>`, mais `git ls-files --others --exclude-standard`; commits com `git log <fixed>..HEAD --oneline`).
2. **Spec de origem:** procure no caminho do brief (ou em `docs/`, `specs/`, `.scratch/`). Sem spec, registre "sem spec" e pule o eixo Spec.
3. **Padrões:** leia os documentos de padrão do repo (`CODING_STANDARDS.md`, `CONTRIBUTING.md` etc.) e aplique o baseline de code smells do Fowler (Refactoring, cap. 3). O padrão documentado do repo sobrescreve o baseline; onde o repo endossa algo que o baseline apontaria, suprima.
4. **Dois eixos em passadas separadas:** avalie **Standards** (padrões do repo + baseline) e **Spec** (fidelidade à spec/ticket de origem) sem misturar achados de um eixo com o outro.
5. **Achados acionáveis:** cada um com severidade, `arquivo:linha` e evidência, limitado ao que está na spec ou nos padrões/baseline. A correção é do executor dono.

Retorne curto:
```text
Status: PASS | FAIL | BLOQUEADO
Fixed point: <ref + resumo do diff/commits>
Spec: <caminho | sem spec>
Standards: <fontes lidas + achados>
Spec axis: <aderência/achados ou "sem spec">
Falhas: <severidade + arquivo:linha + evidência + executor sugerido>
Arquivos alterados: nenhum
```
