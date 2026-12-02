VERDICT: PASS

- Diff: solo cambia la cadena de error en `golden_app/auth.py` y la aserción en `tests/test_auth.py`. La lógica de autenticación no cambia.
- El mensaje nuevo ("usuario o contraseña incorrectos") es genérico. No distingue usuario inexistente de contraseña mala, así que no hay enumeración de usuarios.
- No se añaden secretos, dependencias, entradas ni E/S nuevas.
- Nota no bloqueante, ya existía antes del diff y está fuera de alcance: `PASSWORD = "s3cret"` está en código y se compara con `==`, que no es de tiempo constante.
- Gate: PASS.
