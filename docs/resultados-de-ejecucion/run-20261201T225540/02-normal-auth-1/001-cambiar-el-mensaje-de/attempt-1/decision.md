APPROVE

El diff cumple la spec:
- `golden_app/auth.py`: solo cambia el string de error a "usuario o contraseña incorrectos". La lógica y la forma del dict no cambian.
- `tests/test_auth.py`: la aserción se actualizó al mensaje nuevo.
- No hay cambios fuera de alcance (2 archivos, como indica la spec).

Checks y revisiones:
- Gate de checks: PASS.
- review-code: PASS.
- review-security: PASS. El mensaje es genérico y no permite enumerar usuarios. La contraseña hardcodeada `PASSWORD = "s3cret"` ya existía, no forma parte del diff y es una app de demostración, así que no bloquea.

Nota para el script: la superficie `auth` puede exigir aprobación humana según la política. Si es así, el job quedará aparcado hasta que una persona decida. Desde el punto de vista técnico no hay objeciones.
