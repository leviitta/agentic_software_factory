STATUS: READY

T1: `divide` en golden_app/calc.py lanza `ValueError('division por cero')` si b == 0.
- checks.sh --fast: ALL GREEN (4 passed).
- Verificación python -c directa no se pudo correr (guard bloquea saltos de línea); cubierta por tests.
- Sin commit: lo hace la gate.
