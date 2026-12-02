# Revisión de 001-cambiar-el-mensaje-de: Cambiar el mensaje de error de login

- Rama: `factory/001-cambiar-el-mensaje-de` · base: `main` · riesgo: high · superficies: app, tests, auth
- Aprobación humana **requerida** por la política
- diff_id: `7b497df63e7ac2144671ece82f88f455e8ebc75c7fedff11deeaad34ab4f03ce`
- Costo del job: $0.621 medido + ~$0.00 estimado

Revisa con `git diff main...factory/001-cambiar-el-mensaje-de` y aprueba con `factory/bin/job approve 001-cambiar-el-mensaje-de`.

## Spec (primeras 40 líneas)

# Spec — Cambiar el mensaje de error de login

## Objetivo
`golden_app.auth.login` debe devolver `"usuario o contraseña incorrectos"` en lugar de `"credenciales inválidas"` cuando las credenciales no coinciden.

## Alcance
- `golden_app/auth.py` (línea 8): cambiar solo el string del campo `error`. Sin cambios en la lógica de autenticación ni en la forma del dict (`{"ok": False, "error": ...}`).
- `tests/test_auth.py` (línea 9): actualizar la aserción al nuevo mensaje.
- Fuera de alcance: cualquier otro archivo; no hay otras referencias al mensaje antiguo (verificado con grep).

## Riesgos / suposiciones
- Superficie `auth`: la config eleva el riesgo y puede requerir aprobación humana; el cambio en sí es solo texto.
- Suposición: ningún consumidor externo depende del string antiguo.

## Criterios de aceptación
1. `login("admin", "mala") == {"ok": False, "error": "usuario o contraseña incorrectos"}`.
2. `python -m pytest tests/test_auth.py` pasa.
3. `grep "credenciales inválidas"` fuera de `factory/` no devuelve resultados.

## Tareas
- T1 (backend-implementer): editar `golden_app/auth.py`.
- T2 (qa-test-implementer, depende de T1): editar `tests/test_auth.py`.

## EGM
Fast-track (draft + review): cambio trivial de un string, sin ambigüedad.

## Cambios

```
golden_app/auth.py | 2 +-
 tests/test_auth.py | 2 +-
 2 files changed, 2 insertions(+), 2 deletions(-)
```

## Gate

```json
{
  "verdict": "PASS",
  "attempt": 1,
  "sha": "cffbd1acb79f235e88d77c763da847019dc50823",
  "steps": [
    {
      "tipo": "test",
      "etiqueta": "Tests",
      "exit": 0,
      "conteo": 4
    }
  ],
  "counts": {
    "Tests": 4
  },
  "unknown_counts": [],
  "canary": "no válido",
  "holdout": "skipped: sin commands.holdout"
}
```
