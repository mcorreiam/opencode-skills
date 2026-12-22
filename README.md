# OpenCode Skills

Coleção pessoal de skills do OpenCode e o guia de setup do ambiente.

## Estrutura

Cada skill vive em sua própria pasta dentro de `skills/`, seguindo o formato
esperado pelo loader do OpenCode (`**/SKILL.md`):

```
opencode-skills/
├── README.md
├── OPENCODE_SETUP.md          # guia de instalação do zero do OpenCode
├── bin/
│   ├── herdr-opencode-worker  # sobe worker opencode com modelo/variante fixos
│   └── orquestrador-doctor    # Passos 0 e 1 da skill orquestrador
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
    │   └── templates.md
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
    │   └── agents/              # perfis V2: orquestrador, planejador, pesquisador, exec-1..3
    │       ├── orquestrador.md
    │       ├── planejador.md
    │       ├── pesquisador.md
    │       ├── exec-1.md
    │       ├── exec-2.md
    │       └── exec-3.md
    ├── recontar-historia-infantil/
    │   ├── SKILL.md
    │   └── references/regras-literatura-infantil.md
    ├── slices/
    │   └── SKILL.md
    ├── sync-provider-models/
    │   ├── SKILL.md
    │   └── scripts/
    └── save-setup-instructions/
        └── SKILL.md
```

## Skills disponíveis

| Skill | Descrição |
| :--- | :--- |
| `audit-agent-context` | Audita e diagnostica Prompt Engineering e Context Engineering de agentes de IA cruzando traces reais com o código do loop, tools, schemas e memória multi-turno. |
| `create-skill` | Cria ou refatora skills enxutas para agentes combinando os princípios de escrita e poda do Matt Pocock (`writing-for-agents`) com validação e empacotamento autônomos. |
| `discovery` | Conduz o discovery de produto e arquitetura via entrevista implacável (`grill-with-docs`), Navalha de Occam, Deep Modules (`codebase-design`) e `writing-for-agents` para gerar `README.md`, `ARQUITETURA.md` e `AGENTS.md` sincronizados. |
| `devspec` | Transforma discovery em spec build-ready no padrão `to-spec` (Problem/Solution/Stories/Decisions/Testing/Out-of-scope) + apêndices Telas/Contratos, com seams acordadas e publicação `ready-for-agent`. |
| `esteira-dev` | Roteia demandas pelo pipeline local `discovery -> devspec -> slices -> implement-spec/implement -> code-review` com gates humanos e higiene de janela (sem executar o trabalho das fases) — v0.2 com Modo de Cadência (`checkpoint-vertical` vs `autonomo-marco`) e Retro de Marco & Replan. |
| `evolution-api` | Guia da Evolution API para WhatsApp — webhooks, envio de mensagens e diagnóstico (com `references/evolution-api-reference.md`). |
| `flow-mattpocock` | Conduz demandas pelo pipeline Matt Pocock (classifica, roteia, preserva gates e invariantes). |
| `gsheets-edit` | Edita Google Sheets via API `USER_ENTERED` — fórmulas, decimais com vírgula, abas, design com filtros, gráficos e estatísticas. |
| `list-past-sessions` | Lista sessões anteriores do OpenCode em tabela Markdown (ID, nome, datas) — com `scope=current`/`all`. |
| `orquestrador` | Prepara no Herdr 6 papéis fixos: coordenador (sessão atual, perfil `orquestrador`), planejador (`opencode-go/kimi-k3.1-pro#high`), pesquisador isolado (`opencode-go/mimo-v2.6-pro#medium` | `opencode-go/minimax-m4#high`, em `~/agentes/pesquisador`) e 3 executores especializados (`deepseek-v4.1-flash#low`, `glm-5.3-flash#low`, `qwen3.8-flash#low`) com perfis OpenCode V2 e permissões próprias. Grade 40/60: coordenador+planejador à esquerda, 2x2 à direita (3 executores + pesquisador). Encerra na prontidão; handoff de 5 campos, envelope fechado, escada de escalonamento, troca de modelo no mesmo painel e cota em `DELEGACAO.md`. |
| `recontar-historia-infantil` | Reconta transcrições literais de histórias inventadas por crianças em histórias infantis com começo, meio e fim, preservando a voz original. |
| `slices` | Fatia uma spec `devspec` em tickets tracer-bullet verticais com blocking edges, prontos para `implement` com TDD nas seams — v0.3 com guardrails S00 (fronteira do Monolito Modular, trava anti-hardcode de tokens, contrato API executável, subida local + seed), 4 níveis de verificação e `vibetest ux-audit` no fecho da UI. |
| `sync-provider-models` | Verifica e sincroniza modelos de providers do opencode consultando a API remota `/models` e diff contra o cache local. |
| `save-setup-instructions` | Grava novas orientações no `OPENCODE_SETUP.md`, criando-o se necessário. |

## Instalação

Copie a pasta da skill para o diretório global de skills do OpenCode:

```bash
cp -r skills/<nome-da-skill> ~/.config/opencode/skills/
```

Valide o carregamento:

```bash
opencode debug skill
```

Reinicie o OpenCode após instalar ou alterar skills.

Os scripts de apoio ficam em `bin/` e vão para `~/.local/bin`:

```bash
cp -p bin/* ~/.local/bin/
```

Symlink (`ln -sfn "$PWD/bin/<script>" ~/.local/bin/<script>`) evita drift entre repo e instalado.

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
