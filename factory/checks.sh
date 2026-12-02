#!/usr/bin/env bash
# factory/checks.sh — plantilla genérica (Python con uv). `software-factory init --write` la reemplaza por los comandos de tu proyecto;
# mientras conserve la línea marcadora de plantilla, la gate la trata como sin configurar y estaciona el job para revisión humana.
# Lo ejecuta factory/bin/job en el gate, SIEMPRE desde el checkout principal.
#   --full  todo (gate)      --fast  sin integración (verificación local del implementador)
# Cada paso va con fstep <lint|typecheck|test> <etiqueta> <comando>: así la gate sabe qué se verificó.
set -euo pipefail
MODE="${1:---full}"

# --- fstep (begin): ejecuta un paso y lo reporta en $FACTORY_CHECKS_REPORT (docs/designs/factory-trustworthy.md, sección 3)
FALLO=0
_sum_passed() { awk '{ while (match($0, /[0-9]+ passed/)) { s += substr($0, RSTART, RLENGTH - 7); f = 1; $0 = substr($0, RSTART + RLENGTH) } } END { if (f) print s + 0 }'; }
contar_tests() {  # tipo comando archivo: imprime el conteo de tests ejecutados, o "unknown" si no se puede leer
  local tipo=$1 cmd=$2 f=$3 n=""
  if [ "$tipo" != test ]; then echo unknown; return 0; fi
  if [ "$cmd" = go ]; then grep -c '"Action":"pass".*"Test":' "$f" || true; return 0; fi
  n=$({ grep -E '^Tests:' "$f" || true; } | _sum_passed)  # jest y vitest
  if [ -z "$n" ]; then n=$({ grep -E 'test result: ok\.' "$f" || true; } | _sum_passed); fi  # cargo test
  if [ -z "$n" ]; then n=$(_sum_passed < "$f"); fi  # pytest
  echo "${n:-unknown}"
}
fstep() {  # fstep <lint|typecheck|test> <etiqueta> <comando...>
  local tipo=$1 etiqueta=$2; shift 2
  local salida codigo conteo; salida=$(mktemp)
  if [ "$tipo" = test ] && [ "${1:-}" = go ]; then set -- "$@" -json; fi
  set +e; "$@" 2>&1 | tee "$salida"; codigo=${PIPESTATUS[0]}; set -e
  conteo=$(contar_tests "$tipo" "${1:-}" "$salida")
  if [ -n "${FACTORY_CHECKS_REPORT:-}" ]; then
    printf '%s\t%s\t%s\t%s\n' "$tipo" "$etiqueta" "$codigo" "$conteo" >> "$FACTORY_CHECKS_REPORT"
  fi
  rm -f "$salida"
  if [ "$codigo" -ne 0 ]; then
    if [ "${FACTORY_CANARY:-}" = 1 ]; then FALLO=1; else return "$codigo"; fi
  fi
}
# --- fstep (end)

echo "[1/4] Lint & format"
# FACTORY-TEMPLATE-UNCONFIGURED
fstep lint "Lint & format (1/2)" uv run ruff check .
fstep lint "Lint & format (2/2)" uv run ruff format --check .
echo "[2/4] Typecheck"
fstep typecheck "Typecheck" uv run pyright
echo "[3/4] Unit"
fstep test "Unit" uv run pytest tests/unit -q --tb=short
if [[ "$MODE" == "--full" ]]; then
  echo "[4/4] Integration"
  fstep test "Integration" uv run pytest tests/integration -q --tb=short
fi
if [ "$FALLO" = 1 ]; then exit 1; fi
echo "checks.sh ($MODE): ALL GREEN"
