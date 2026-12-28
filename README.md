# OpenCode Skills

Coleção pessoal de skills do OpenCode e o guia de setup do ambiente.

## Estrutura

Cada skill vive em sua própria pasta dentro de `skills/`, seguindo o formato
esperado pelo loader do OpenCode (`**/SKILL.md`):

```
opencode-skills/
├── README.md
├── OPENCODE_SETUP.md          # guia de instalação do zero do OpenCode
├── .githooks/pre-commit       # roda verify-skills no commit (core.hooksPath=.githooks)
├── .github/workflows/verify-skills.yml
├── scripts/
│   └── verify-skills.sh       # guardrail: versões, sync, whitespace, higiene git (--strict)
├── bin/
│   ├── herdr-opencode-worker  # sobe worker opencode com modelo/variante fixos
│   ├── orquestrador-doctor    # Passos 0 e 1 da skill orquestrador
│   ├── orquestrador-ready     # Passo 2 (caminho feliz) da skill orquestrador
│   ├── herdr-prompt           # envia brief a agente Herdr via arquivo/stdin (sem expansão shell)
│   ├── herdr-agents           # listagem compacta dos agentes Herdr da aba
│   └── yt-transcript          # transcript limpo de vídeo YouTube (yt-dlp, legenda auto)
├── plugin/
│   └── see-image.js           # vision bridge para modelos sem visão
├── variants/
│   └── orquestrador-gemini/   # variante da skill orquestrador para o Gemini
│       └── SKILL.md
└── skills/
    ├── audit-agent-context/
    │   ├── SKILL.md
    │   ├── agents/openai.yaml
    │   └── references/
    ├── create-skill/
    │   ├── SKILL.md
    │   ├── agents/openai.yaml
    │   └── references/writing-principles.md
    ├── devspec/
    │   ├── SKILL.md
    │   └── references/template.md
    ├── discovery/
    │   ├── SKILL.md
    │   ├── templates.md
    │   ├── references/visual.md
    │   └── scripts/stitch_mockup.py
    ├── esteira-dev/
    │   ├── SKILL.md
    │   └── agents/openai.yaml
    ├── evolution-api/
    │   ├── SKILL.md
    │   └── references/evolution-api-reference.md
    ├── flow-mattpocock/
    │   └── SKILL.md
    ├── gsheets-edit/
    │   ├── SKILL.md
    │   ├── charts.md
    │   ├── design.md
    │   └── locale.md
    ├── list-past-sessions/
    │   ├── SKILL.md
    │   └── scripts/
    ├── orquestrador/
    │   ├── SKILL.md
    │   ├── DELEGACAO.md
    │   ├── QA-PLAYBOOK.md
    │   └── agents/              # perfis V2: orquestrador, planejador, pesquisador, exec-1..3, qa
    │       ├── orquestrador.md
    │       ├── planejador.md
    │       ├── pesquisador.md
    │       ├── exec-1.md
    │       ├── exec-2.md
    │       ├── exec-3.md
    │       └── qa.md
    ├── recontar-historia-infantil/
    │   ├── SKILL.md
    │   └── references/regras-literatura-infantil.md
    ├── slices/
    │   └── SKILL.md
    ├── sync-provider-models/
    │   ├── SKILL.md
    │   └── scripts/
    ├── save-setup-instructions/
    │   └── SKILL.md
    └── vibetest-server/
        └── SKILL.md
```

## Skills disponíveis

| Skill | Versão | Descrição |
| :--- | :--- | :--- |
| `audit-agent-context` | — | Audita e diagnostica Prompt Engineering e Context Engineering de agentes de IA cruzando traces reais com o código do loop, tools, schemas e memória multi-turno. |
| `create-skill` | — | Cria ou refatora skills enxutas para agentes combinando os princípios de escrita e poda do Matt Pocock (`writing-for-agents`) com validação e empacotamento autônomos. |
| `discovery` | `1.5.0` | Conduz o discovery de produto e arquitetura via entrevista implacável (`grill-with-docs`), Navalha de Occam, Deep Modules (`codebase-design`) e `writing-for-agents` para gerar `README.md`, `ARQUITETURA.md` e `AGENTS.md` sincronizados — v1.5 com direção visual **mockup-first** (entrevista ≤5 perguntas, dois candidatos estruturais por tela via **Stitch** com `scripts/stitch_mockup.py` sem base64 no contexto, review **`design-craft`** `Take / Keep / Fix first / Then` + 1 passada de Fix first antes do gate humano, `final.png` + `contrato.md` + SHA-256; fallback automático HTML + Chrome/Playwright se sem cota/chave; sem UI = N/A). |
| `devspec` | `0.5.0` | Transforma discovery em spec build-ready no padrão `to-spec` (Problem/Solution/Stories/Decisions/Testing/Out-of-scope) + apêndices Telas/Contratos, com seams acordadas e publicação `ready-for-agent` — v0.5 referencia mockup final (path + SHA-256) no Apêndice A e compara print × mockup no nível 4. |
| `esteira-dev` | — | Roteia demandas pelo pipeline local `discovery -> devspec -> slices -> implement-spec/implement -> code-review` com gates humanos e higiene de janela (sem executar o trabalho das fases) — v0.2 com Modo de Cadência (`checkpoint-vertical` vs `autonomo-marco`) e Retro de Marco & Replan. |
| `evolution-api` | — | Guia da Evolution API para WhatsApp — webhooks, envio de mensagens e diagnóstico (com `references/evolution-api-reference.md`). |
| `flow-mattpocock` | — | Conduz demandas pelo pipeline Matt Pocock (classifica, roteia, preserva gates e invariantes). |
| `gsheets-edit` | — | Edita Google Sheets via API `USER_ENTERED` — fórmulas, decimais com vírgula, abas, design com filtros, gráficos e estatísticas. |
| `list-past-sessions` | — | Lista sessões anteriores do OpenCode em tabela Markdown (ID, nome, datas) — com `scope=current`/`all`. |
| `orquestrador` | — | Prepara no Herdr 6 papéis fixos: coordenador (sessão atual, perfil `orquestrador`), planejador (`opencode-go/kimi-k3.2-flash#max`; fallback/escalonamento `opencode-go/kimi-k3.1-pro#max`), pesquisador isolado (`opencode-go/minimax-m3.1-flash#high` \| `opencode-go/minimax-m3#thinking`, em `~/agentes/pesquisador`) e 3 executores especializados (`deepseek-v4.1-flash#high`, `deepseek-v4.1-flash-1214#high`, `qwen3.8-flash#medium`) com perfis OpenCode V2 e permissões próprias. Grade 40/60: coordenador+planejador à esquerda, 2x2 à direita (3 executores + pesquisador). QA (`qa`, `deepseek-v4.1-flash#high` \| `mimo-v2.6-pro#medium`) sobe **sob demanda** em aba própria para testar entregas com testes do projeto + `vibetest` + `vibetest-server`, sem editar código de produto. Encerra na prontidão; gate visual de mockup aprovado para UI estrutural (candidatos Stitch + review `design-craft` gerados pelo `exec-3` em `docs/design/mockups/**` e escolha humana no coordenador; ajuste pontual reutiliza mockup vigente), handoff de 5 campos com `Mockup aprovado` para UI, QA com comparação `print × mockup` nos viewports quando houver mockup, workers `--standalone` subidos pelo `herdr-opencode-worker` com allowlist de MCP por papel (`plan` sem MCPs; `exec-1..3` `context7`; `qa` `context7` + `playwright`), brief do QA, envelope fechado, escada de escalonamento, troca de modelo no mesmo painel e cota em `DELEGACAO.md`. |
| `recontar-historia-infantil` | — | Reconta transcrições literais de histórias inventadas por crianças em histórias infantis com começo, meio e fim, preservando a voz original. |
| `slices` | `0.4.0` | Fatia uma spec `devspec` em tickets tracer-bullet verticais com blocking edges, prontos para `implement` com TDD nas seams — v0.4 com guardrails S00 (fronteira do Monolito Modular, trava anti-hardcode de tokens, contrato API executável, subida local + seed), 4 níveis de verificação e fecho de UI comparando print × mockup final aprovado nos viewports acordados (`vibetest ux-audit` como complemento). |
| `sync-provider-models` | — | Verifica e sincroniza modelos de providers do opencode consultando a API remota `/models` e diff contra o cache local. |
| `vibetest-server` | — | Opera o serviço local de auditoria web VibeTest Server (`~/projects/vibetest-server`): subir, rodar auditorias via REST/MCP, consumir relatório/achados, executar caso pontual e promover casos para `.vibetest/suite/`. |
| `save-setup-instructions` | — | Grava novas orientações no `OPENCODE_SETUP.md`, criando-o se necessário. |

## Instalação

Copie a pasta da skill para o diretório global de skills do OpenCode:

```bash
cp -r skills/<nome-da-skill> ~/.config/opencode/skills/
```

Reinicie o OpenCode após instalar ou alterar skills (nesta versão o CLI não expõe comando para listar skills).

Os scripts de apoio ficam em `bin/` e vão para `~/.local/bin`:

```bash
cp -p bin/* ~/.local/bin/
```

Symlink (`ln -sfn "$PWD/bin/<script>" ~/.local/bin/<script>`) evita drift entre repo e instalado.

### Verificação automática

`scripts/verify-skills.sh` valida versões de frontmatter × README, teto de linhas do `discovery/SKILL.md`, trailing whitespace, comandos obsoletos, executáveis de `bin/` e sincronização byte a byte com `~/projects/esteira-dev` (incluindo `skills/esteira-dev/SKILL.md` e `skills/discovery/scripts/stitch_mockup.py`, quando o canônico está presente) e reporta higiene git (`warn` para untracked em `skills/.githooks/.github` e tracked sujo; `--strict` bloqueia untracked nas áreas `skills/<nome>`/`.githooks`/`.github` que estiverem no staging do commit). Rode com `./scripts/verify-skills.sh` (modo local) ou `./scripts/verify-skills.sh --no-sync --strict` (como no CI e no pre-commit via `verify-skills --strict`). Ative o hook local:

```bash
git config core.hooksPath .githooks
```

O CI (`.github/workflows/verify-skills.yml`) roda a checagem intra-repo (`--no-sync`) em push/PR.

### Helpers de execução

- `herdr-prompt <target> <arquivo|-> [opções]` — envia briefs longos sem expansão de shell (preserva crases, `$` e aspas). Use arquivo ou heredoc em vez de colar o texto inline.
- `herdr-agents` — lista compacta dos agentes da aba atual (`--all` para todas).
- `yt-transcript <url> [--lang pt-orig] [--out arquivo.txt]` — transcript limpo de YouTube via `yt-dlp --extractor-args youtube:player_client=mweb` + legendas automáticas.

## Variantes

`variants/` guarda versões de uma skill adaptadas a outro harness. Fica fora de `skills/` de propósito: o loader do OpenCode não deve registrar duas skills com o mesmo `name`.

- `variants/orquestrador-gemini/` — variante da skill `orquestrador` adaptada ao Gemini (`invoke_subagent`, `ask_question`, caminho do gemini para a skill `herdr`), espelhando os 6 papéis fixos, a grade 40/60, os nomes `<tN>-*`, o mapa de modelos validado e os protocolos de delegação; usa `herdr agent start`/`herdr pane run` no lugar do helper (usa o helper se disponível). Instalada em `~/.gemini/config/skills/orquestrador` por symlink. O alvo antigo `muse-spark-1.3-contributor` foi substituído pelo mapa `opencode-go` validado; o runtime Gemini não foi validado ao vivo nesta máquina.

## Adicionando uma nova skill

1. Crie a pasta `skills/<nome-da-skill>/` com nome em minúsculas e hifens
   (o loader não aceita `_`).
2. Adicione o `SKILL.md` com frontmatter contendo pelo menos `name` (igual ao
   nome da pasta) e `description` (o que faz e quando usar).
3. Atualize a tabela deste README.
4. Commit e push neste repositório.
