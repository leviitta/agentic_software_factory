VERDICT: PASS

- Diff: 2 archivos, solo string de error en `golden_app/auth.py` y aserción en `tests/test_auth.py`. Coincide con spec (T1, T2).
- Lógica de auth y forma del dict intactas. Sin cambios fuera de alcance.
- Checks gate: PASS.
- EGM drift: ninguno. Sin código redundante, sin nuevos god nodes.
- Nota (no bloqueante): el mensaje nuevo no revela cuál campo falló, sin enumeración de usuarios. OK.
