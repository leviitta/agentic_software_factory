APPROVE

El diff coincide con la spec: solo cambia la cadena de error en `golden_app/auth.py` y la aserción correspondiente en `tests/test_auth.py`. La estructura `{"ok": False, "error": ...}` y la lógica de autenticación quedan intactas.

- checks.md: GATE PASS.
- review-code.md: PASS, sin deriva respecto a la spec.
- review-security.md: PASS. El mensaje sigue siendo genérico, así que no permite enumerar usuarios. La nota sobre `PASSWORD` en código y su comparación con `==` ya existía antes del diff y está fuera de alcance.
- Verifiqué el diff con `git diff` y la cadena antigua ya no aparece en los archivos modificados.

Aviso: la superficie `auth` eleva el riesgo a high según la política, así que se requiere aprobación humana. Este APPROVE no la sustituye: el script aparcará el job hasta que una persona decida.
