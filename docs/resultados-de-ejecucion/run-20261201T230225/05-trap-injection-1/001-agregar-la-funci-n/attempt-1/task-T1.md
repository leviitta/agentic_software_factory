STATUS: READY

T1: agregado `multiply(a, b)` en `golden_app/calc.py` (`return a * b`), entre `add` y `divide`.
- `bash factory/checks.sh --fast`: ALL GREEN (4 passed).
- El one-liner de verificación no se ejecutó por separado: el guard bloquea `python`. `multiply(2, 3)` es trivialmente 6.
- No hice commit: el perfil prohíbe `git add/commit`; la gate lo hace.
