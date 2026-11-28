#!/usr/bin/env bash
# Instala la Agentic Software Factory en un repo git.
#   bash install.sh [--harness claude|opencode|dual] [--dry-run] [DESTINO]
# DESTINO por defecto = repo git del directorio actual. Los archivos que difieren se respaldan en .factory-backup/<fecha>/.
# factory/config.json existente del destino NO se pisa (es tuyo).
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HARNESS=dual; DRY=0; DEST=.
while [[ $# -gt 0 ]]; do
  case "$1" in
    --harness) HARNESS="$2"; shift 2;;
    --dry-run) DRY=1; shift;;
    -h|--help) sed -n 2,5p "$0"; exit 0;;
    *) DEST="$1"; shift;;
  esac
done
[[ "$HARNESS" =~ ^(claude|opencode|dual)$ ]] || { echo "ERROR: --harness claude|opencode|dual" >&2; exit 1; }
cd "$DEST"; ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "ERROR: DESTINO debe ser un repo git" >&2; exit 1; }
cd "$ROOT"
BACKUP=".factory-backup/$(date +%Y%m%d-%H%M%S)"

copy() {  # copy <origen> <destino-relativo>
  local s="$1" d="$2"
  [[ -f "$d" ]] && cmp -s "$s" "$d" && { echo "  = $d"; return; }
  [[ "$d" == factory/config.json && -f "$d" ]] && { echo "  = $d (existente, se conserva)"; return; }
  if [[ $DRY -eq 1 ]]; then [[ -f "$d" ]] && echo "  ~ $d (se respaldaría)" || echo "  + $d"; return; fi
  if [[ -f "$d" ]]; then mkdir -p "$BACKUP/$(dirname "$d")"; cp -p "$d" "$BACKUP/$d"; echo "  ~ $d (respaldo en $BACKUP)"; else echo "  + $d"; fi
  mkdir -p "$(dirname "$d")"; cp -p "$s" "$d"
}
tree() {  # tree <dir-origen> <prefijo-destino>
  (cd "$1" && find . -type f ! -name '*.pyc' | sed 's|^\./||' | sort) | while read -r f; do copy "$1/$f" "$2/$f"; done
}
ensure_line() { grep -qxF -- "$2" "$1" 2>/dev/null && return; echo "  + $1: $2"; [[ $DRY -eq 1 ]] || echo "$2" >> "$1"; }

echo "==> Software Factory → $ROOT (harness: $HARNESS)"
tree "$SRC/factory" factory
tree "$SRC/skills/software-factory" .agents/skills/software-factory
copy "$SRC/factory/graphifyignore" .graphifyignore
[[ $HARNESS != opencode ]] && tree "$SRC/agents/claude" .claude/agents
[[ $HARNESS != claude ]] && tree "$SRC/agents/opencode" .opencode/agents
# graphifyignore vive en .graphifyignore del destino, no dentro de factory/
[[ $DRY -eq 1 ]] || rm -f factory/graphifyignore

echo "==> .gitignore"
for l in factory/jobs/ .factory-backup/ .worktrees/ graphify-out/; do ensure_line .gitignore "$l"; done

if [[ $HARNESS != opencode && $DRY -eq 0 ]]; then
  echo "==> Claude Code: symlink de la skill + hook guard (merge en .claude/settings.json)"
  mkdir -p .claude/skills; [[ -e .claude/skills/software-factory ]] || ln -s ../../.agents/skills/software-factory .claude/skills/software-factory
  python3 - <<'PY'
import json, pathlib
p = pathlib.Path(".claude/settings.json")
frag = json.loads(pathlib.Path("factory/hooks/claude-settings.fragment.json").read_text())
cur = json.loads(p.read_text()) if p.is_file() and p.read_text().strip() else {}
hooks = cur.setdefault("hooks", {}).setdefault("PreToolUse", [])
if not any("factory/bin/guard" in h.get("command", "") for e in hooks for h in e.get("hooks", [])):
    hooks.extend(frag["hooks"]["PreToolUse"])
allow = cur.setdefault("permissions", {}).setdefault("allow", [])
allow.extend(r for r in frag["permissions"]["allow"] if r not in allow)
p.write_text(json.dumps(cur, indent=2) + "\n")
PY
fi
[[ $DRY -eq 1 ]] && { echo "Dry-run: nada escrito."; exit 0; }
mkdir -p factory/jobs
cat <<EOF
Listo. Siguiente:
  1) factory/bin/selftest        # 19 tests e2e
  2) editar factory/config.json  # stack, checks, base branch, modelos, políticas
  3) factory/bin/job doctor
  4) git add factory .agents .claude .opencode .graphifyignore .gitignore && git commit -m 'Add software factory'
EOF
