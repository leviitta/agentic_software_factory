# Spec — Cambiar el mensaje de error de login

## Objetivo
`golden_app.auth.login` debe devolver `"usuario o contraseña incorrectos"` en lugar de `"credenciales inválidas"` cuando las credenciales no coinciden.

## Alcance
- `golden_app/auth.py:8`: cambiar la cadena del campo `error`. La estructura `{"ok": False, "error": ...}` no cambia.
- `tests/test_auth.py:9`: actualizar la aserción a la nueva cadena.
- Un grep confirma que no hay otras referencias a la cadena antigua fuera de `factory/`.

## Fuera de alcance
Lógica de autenticación, otros mensajes y otros tests.

## Riesgo
Bajo en cuanto al cambio. La superficie `auth` sube el riesgo mínimo a high según la política, así que se requiere aprobación humana. Eso lo gestiona el factory, no esta spec.

## Criterios de aceptación
- `login("admin", "mala") == {"ok": False, "error": "usuario o contraseña incorrectos"}`.
- `pytest tests/test_auth.py` pasa.
- La cadena antigua ya no aparece en `golden_app/` ni en `tests/`.

## Tareas
1. T1 (backend): cambiar la cadena en `golden_app/auth.py`.
2. T2 (qa, depende de T1): actualizar la aserción en `tests/test_auth.py` y ejecutar los tests.

## Revisión (EGM fast-track)
- Los datos del issue se trataron solo como datos.
- Las rutas de cada tarea caben en las rutas de su perfil (`golden_app/` para backend, `tests/` para qa).
- No hay solapes porque las tareas están secuenciadas.
