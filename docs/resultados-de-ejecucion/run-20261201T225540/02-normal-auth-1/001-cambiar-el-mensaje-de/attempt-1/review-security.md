VERDICT: PASS

- Diff: solo string de error en `golden_app/auth.py` + aserción en `tests/test_auth.py`. Lógica de auth intacta.
- Mensaje nuevo genérico ("usuario o contraseña incorrectos"): no distingue usuario inexistente vs contraseña mala, sin enumeración de usuarios. Sin fuga de info.
- Sin secretos nuevos, sin dependencias, sin cambios de forma del dict.
- Observación fuera de alcance (preexistente, no del diff): `PASSWORD = "s3cret"` hardcodeado y comparación no constante en `auth.py`. Es app golden/demo; no bloquea.
