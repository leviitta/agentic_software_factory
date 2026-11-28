#!/usr/bin/env bash
# Instala la fábrica en un repo git sin uv/pip:  bash install.sh [--harness LISTA] [--dry-run] [DESTINO]
# Es un wrapper de software_factory/cli.py (misma lógica que `software-factory install`).
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/software_factory/cli.py" install "$@"
