#!/usr/bin/env bash
# factory/checks.sh — lo ejecuta factory/bin/job en el gate, SIEMPRE desde el checkout principal
# (el branch del job no puede cambiarlo: factory/ es ruta protegida).
#   --full  lint + typecheck + unit + integration   (gate)
#   --fast  lint + typecheck + unit                 (verificación local del implementador)
set -euo pipefail
MODE="${1:---full}"

echo "[1/4] Lint & format"
uv run ruff check . && uv run ruff format --check .
echo "[2/4] Typecheck"
uv run pyright
echo "[3/4] Unit"
uv run pytest tests/unit -q --tb=short
if [[ "$MODE" == "--full" ]]; then
  echo "[4/4] Integration"
  uv run pytest tests/integration -q --tb=short
fi
echo "checks.sh ($MODE): ALL GREEN"
