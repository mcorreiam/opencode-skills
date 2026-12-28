#!/usr/bin/env bash
# verify-skills — guardrail mecânico das skills e do catálogo opencode-skills.
# Valida: versões nos frontmatters × README, teto de linhas do discovery,
# trailing whitespace, comandos obsoletos, executáveis em bin/ e sincronização
# byte a byte com o canônico esteira-dev (quando presente).
set -uo pipefail

SCRIPT_PATH="$(readlink -f "${BASH_SOURCE[0]}")"
ROOT="$(cd "$(dirname "$SCRIPT_PATH")/.." && pwd)"
CANON="${ESTEIRA_DEV_DIR:-$HOME/projects/esteira-dev}"
SKIP_SYNC=0
STRICT=0
REPO_ONLY=""
while [ $# -gt 0 ]; do
  case "$1" in
    --no-sync) SKIP_SYNC=1; shift ;;
    --strict) STRICT=1; shift ;;
    --repo) REPO_ONLY="${2:?--repo requer caminho}"; shift 2 ;;
    *) echo "opção desconhecida: $1 (use --no-sync, --strict e/ou --repo <dir>)" >&2; exit 2 ;;
  esac
done
if [ -n "$REPO_ONLY" ]; then
  REPO_ONLY="$(cd "$REPO_ONLY" 2>/dev/null && pwd)" || { echo "erro: --repo não é diretório: $REPO_ONLY" >&2; exit 2; }
fi

FAIL=0
ok()  { printf 'ok    %s\n' "$1"; }
err() { printf 'FALHA %s\n' "$1" >&2; FAIL=1; }
warn(){ printf 'aviso %s\n' "$1"; }

version_of() {
  sed -n 's/^  version:[[:space:]]*//p' "$1" | head -1
}

# 1) Frontmatter version presente e coerente com a tabela do README
for skill in discovery devspec slices; do
  file="$ROOT/skills/$skill/SKILL.md"
  if [ ! -f "$file" ]; then
    err "skill ausente: $file"
    continue
  fi
  v="$(version_of "$file")"
  if [ -z "$v" ]; then
    err "version ausente no frontmatter: skills/$skill/SKILL.md"
  elif grep -Fq "| \`$skill\` | \`$v\` |" "$ROOT/README.md"; then
    ok "versão $skill = $v (frontmatter × README)"
  else
    err "versão de $skill ($v) não bate com a tabela do README"
  fi
done

# 2) Teto do discovery SKILL.md
disc="$ROOT/skills/discovery/SKILL.md"
if [ -f "$disc" ]; then
  n="$(wc -l < "$disc")"
  if [ "$n" -le 165 ]; then
    ok "discovery/SKILL.md com $n linhas (<=165)"
  else
    err "discovery/SKILL.md com $n linhas (>165); mover detalhe para references/"
  fi
fi

# 3) Trailing whitespace nas skills
if grep -rnE '[[:blank:]]+$' "$ROOT/skills" --include='*.md' >/tmp/verify-skills-ws.$$ 2>/dev/null; then
  err "trailing whitespace em:"; sed 's/^/      /' /tmp/verify-skills-ws.$$ >&2
else
  ok "sem trailing whitespace em skills/"
fi
rm -f /tmp/verify-skills-ws.$$

# 4) Comando obsoleto neste CLI (opencode debug skill não existe)
if grep -rn 'opencode debug skill' "$ROOT/README.md" "$ROOT/OPENCODE_SETUP.md" "$ROOT/skills" --include='*.md' >/tmp/verify-skills-cmd.$$ 2>/dev/null; then
  err "comando obsoleto 'opencode debug skill' em:"; sed 's/^/      /' /tmp/verify-skills-cmd.$$ >&2
else
  ok "sem referências a 'opencode debug skill'"
fi
rm -f /tmp/verify-skills-cmd.$$

# 5) Executáveis em bin/
for b in bin/herdr-opencode-worker bin/orquestrador-doctor bin/orquestrador-ready bin/herdr-prompt bin/yt-transcript bin/herdr-agents bin/herdr-wait; do
  if [ -x "$ROOT/$b" ]; then ok "executável $b"; else err "bin ausente ou não executável: $b"; fi
done

# 6) Sincronização com o canônico esteira-dev e symlink ativo
if [ -d "$CANON/skills" ] && [ "$SKIP_SYNC" = 0 ]; then
  for f in \
    skills/discovery/SKILL.md \
    skills/discovery/templates.md \
    skills/discovery/references/visual.md \
    skills/discovery/scripts/stitch_mockup.py \
    skills/devspec/SKILL.md \
    skills/devspec/references/template.md \
    skills/slices/SKILL.md \
    skills/esteira-dev/SKILL.md
  do
    if [ ! -f "$CANON/$f" ]; then
      err "arquivo ausente no canônico: $CANON/$f"
    elif cmp -s "$ROOT/$f" "$CANON/$f"; then
      ok "sync $f"
    else
      err "drift entre opencode-skills e esteira-dev: $f"
    fi
  done
  if [ -L "$HOME/.config/opencode/skills/discovery" ] || [ -e "$HOME/.config/opencode/skills/discovery" ]; then
    got="$(readlink -f "$HOME/.config/opencode/skills/discovery")"
    want="$(readlink -f "$CANON/skills/discovery")"
    if [ "$got" = "$want" ]; then
      ok "symlink discovery -> esteira-dev"
    else
      err "symlink discovery aponta para $got (esperado $want)"
    fi
  else
    warn "symlink ~/.config/opencode/skills/discovery não encontrado"
  fi
  if git -C "$CANON" diff --check >/dev/null 2>&1; then ok "esteira-dev diff --check"; else err "esteira-dev diff --check"; fi
elif [ "$SKIP_SYNC" = 1 ]; then
  ok "checagem cross-repo ignorada (--no-sync)"
else
  warn "canônico não encontrado em $CANON; checagem cross-repo ignorada"
fi

# 7) Working tree do próprio catálogo + higiene git (untracked = erro em --strict; tracked dirty = aviso)
check_repo_hygiene() {
  local dir="$1" label="$2"
  # Em pre-commit, o hook passa --repo <repo-do-commit> para a higiene ser escopada
  # só nesse repo (o outro repo pode ter WIP não relacionado).
  if [ -n "$REPO_ONLY" ]; then
    case "$(cd "$dir" 2>/dev/null && pwd)" in
      "$REPO_ONLY") ;;
      *) return 0 ;;
    esac
  fi
  git -C "$dir" rev-parse --is-inside-work-tree >/dev/null 2>&1 || return 0
  local untracked modified staged_areas area scoped_untracked=""
  # Unstaged WIP de áreas fora do commit não trava pre-commit; em --strict com staging,
  # bloqueia untracked apenas dentro das áreas (skills/<nome>, .githooks, .github) que estão no commit.
  staged_areas="$(git -C "$dir" diff --cached --name-only -- skills .githooks .github 2>/dev/null \
    | awk -F/ '/^skills\//{print $1"/"$2; next} {print $1}' | sort -u || true)"
  if [ "$STRICT" = 1 ] && [ -n "$staged_areas" ]; then
    while IFS= read -r area; do
      [ -n "$area" ] || continue
      local u
      u="$(git -C "$dir" ls-files --others --exclude-standard -- "$area" 2>/dev/null || true)"
      if [ -n "$u" ]; then
        scoped_untracked="${scoped_untracked}${u}\n"
      fi
    done <<<"$staged_areas"
    untracked="$(printf '%b' "$scoped_untracked" | sed '/^$/d')"
  else
    untracked="$(git -C "$dir" ls-files --others --exclude-standard -- skills .githooks .github 2>/dev/null || true)"
  fi
  if [ -n "$untracked" ]; then
    local summary
    summary="$(printf '%s\n' "$untracked" | head -20 | paste -sd ' ' -)"
    if [ "$STRICT" = 1 ]; then
      err "$label tem untracked em área do commit (skills/.githooks/.github) — faça git add neles ou tire a área do staging, senão o commit/push os deixa para trás: $summary"
    else
      warn "$label tem arquivos untracked em skills/.githooks/.github (só entram em commit com git add; pre-commit bloqueia untracked nas áreas commitadas): $summary"
    fi
  else
    ok "$label sem untracked bloqueante em skills/.githooks/.github"
  fi
  modified="$(git -C "$dir" status --porcelain -- skills 2>/dev/null | grep -v '^??' || true)"
  if [ -n "$modified" ]; then
    local n
    n="$(printf '%s\n' "$modified" | wc -l | tr -d ' ')"
    warn "$label tem $n arquivo(s) tracked em skills/ ainda não commitados (WIP local; commit só com autorização do Marco)"
  else
    ok "$label skills/ tracked limpos vs HEAD"
  fi
}

check_repo_hygiene "$ROOT" "opencode-skills"
if [ "$SKIP_SYNC" = 0 ] && [ -d "$CANON/skills" ]; then
  if [ "$(cd "$CANON" 2>/dev/null && pwd)" != "$ROOT" ]; then
    check_repo_hygiene "$CANON" "esteira-dev"
  fi
fi

if git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  if git -C "$ROOT" diff --check >/dev/null 2>&1; then ok "opencode-skills diff --check"; else err "opencode-skills diff --check"; fi
fi

if [ "$FAIL" -ne 0 ]; then
  echo "verify-skills: FALHOU" >&2
  exit 1
fi
echo "verify-skills: ok"
