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
[ "${1:-}" = "--no-sync" ] && SKIP_SYNC=1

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
for b in bin/herdr-opencode-worker bin/orquestrador-doctor bin/herdr-prompt bin/yt-transcript bin/herdr-agents bin/herdr-wait; do
  if [ -x "$ROOT/$b" ]; then ok "executável $b"; else err "bin ausente ou não executável: $b"; fi
done

# 6) Sincronização com o canônico esteira-dev e symlink ativo
if [ -d "$CANON/skills" ] && [ "$SKIP_SYNC" = 0 ]; then
  for f in \
    skills/discovery/SKILL.md \
    skills/discovery/templates.md \
    skills/discovery/references/visual.md \
    skills/devspec/SKILL.md \
    skills/devspec/references/template.md \
    skills/slices/SKILL.md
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

# 7) Working tree do próprio catálogo
if git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  if git -C "$ROOT" diff --check >/dev/null 2>&1; then ok "opencode-skills diff --check"; else err "opencode-skills diff --check"; fi
fi

if [ "$FAIL" -ne 0 ]; then
  echo "verify-skills: FALHOU" >&2
  exit 1
fi
echo "verify-skills: ok"
