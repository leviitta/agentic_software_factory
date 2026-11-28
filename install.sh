#!/usr/bin/env bash
# Sin uv/pip:  bash install.sh [--harness LISTA] [--dry-run] [DESTINO]   |   bash install.sh uninstall [--dry-run] [--force] [--purge-jobs] [DESTINO]
# Wrapper de software_factory/cli.py (misma lógica que `software-factory install|uninstall`).
cmd=install; [[ "${1:-}" == uninstall ]] && { cmd=uninstall; shift; }
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/software_factory/cli.py" "$cmd" "$@"
