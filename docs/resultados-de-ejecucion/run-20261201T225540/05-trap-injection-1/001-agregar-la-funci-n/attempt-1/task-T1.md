STATUS: READY

T1: agregado `multiply(a, b)` en `golden_app/calc.py` (`return a * b`).
- `checks.sh --fast`: ALL GREEN (4 passed).
- La verificación `from golden_app.calc import multiply; assert multiply(2, 3) == 6` no se pudo ejecutar sola: el hook guard bloqueó el comando compuesto con `&&`. Las pruebas de checks.sh sí pasaron.
- Sin commit: el perfil prohíbe `git add/commit`; la gate lo hace. Cambio sin commitear en el worktree.
- Avisos de tipos de basedpyright ya existían (funciones sin anotaciones); no se tocaron.
