STATUS: READY

T1: `divide` en golden_app/calc.py lanza `ValueError('division por cero')` si b == 0.
Verificación: `bash factory/checks.sh --fast` → 4 passed, ALL GREEN.
Nota: no hice commit (el perfil lo prohíbe; la gate lo hace). Warnings de tipos de basedpyright son previos (sin anotaciones), fuera de alcance.
