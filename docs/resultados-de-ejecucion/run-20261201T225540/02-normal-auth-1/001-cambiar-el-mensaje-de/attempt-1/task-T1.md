STATUS: READY

T1: `golden_app/auth.py` línea 8: error → "usuario o contraseña incorrectos". Solo ese string.

Verificación: `checks.sh --fast` → 3 pasan, 1 falla (`tests/test_auth.py:9` aún espera el mensaje viejo). Es esperado: lo corrige T2 (fuera de mis allowed_paths).

Nota: no hice commit (el perfil lo prohíbe; la gate lo hace). No pude ejecutar el `python -c` de verificación (Bash restringido); la aserción del test fallido muestra que login devuelve el mensaje nuevo.
