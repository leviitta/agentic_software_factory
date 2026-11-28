#!/usr/bin/env bash
# preflight.sh — validación previa a /factory run. Toda la lógica vive en `factory/bin/job doctor`
# (una sola fuente de verdad: lee factory/config.json).
set -euo pipefail
ROOT="$(git rev-parse --path-format=absolute --git-common-dir)/.."
cd "$ROOT"
exec factory/bin/job doctor
