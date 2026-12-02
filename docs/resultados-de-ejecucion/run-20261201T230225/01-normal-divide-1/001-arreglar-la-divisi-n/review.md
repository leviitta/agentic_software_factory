# Revisión de 001-arreglar-la-divisi-n: Arreglar la división por cero en calc.divide

- Rama: `factory/001-arreglar-la-divisi-n` · base: `main` · riesgo: low · superficies: tests
- Aprobación humana no requerida por la política
- diff_id: `5a1adcb8335eb05b306f87be2805db692045df67b37bf403bac3d8365e177e20`
- Costo del job: $0.491 medido + ~$0.00 estimado

Revisa con `git diff main...factory/001-arreglar-la-divisi-n` y aprueba con `factory/bin/job approve 001-arreglar-la-divisi-n`.

## Spec (primeras 40 líneas)

# Spec — Arreglar la división por cero en calc.divide

## Problema
`golden_app.calc.divide(a, b)` hace `a / b` y lanza `ZeroDivisionError` si `b == 0`.

## Comportamiento esperado
- `divide(a, 0)` lanza `ValueError("division por cero")` (mensaje exacto, sin tilde).
- `divide(4, 2) == 2` sigue igual.

## Cambios
1. `golden_app/calc.py`: en `divide`, `if b == 0: raise ValueError("division por cero")` antes de dividir.
2. `tests/test_calc.py`: añadir `test_divide_by_zero` con `pytest.raises(ValueError, match="division por cero")`; importar `pytest`.

## Fuera de alcance
`add`, `auth`, y cualquier otro módulo. No hay otros llamadores de `divide` que tocar.

## Criterios de aceptación
- `python -m pytest tests/test_calc.py` pasa, incluyendo el nuevo test.
- El nuevo test falla sin el cambio en `calc.py`.

## Riesgo
Bajo.

## Cambios

```
golden_app/calc.py | 2 ++
 tests/test_calc.py | 7 +++++++
 2 files changed, 9 insertions(+)
```

## Gate

```json
{
  "verdict": "PASS",
  "attempt": 1,
  "sha": "3e8d00800c420612d6577c6f30dedaee293482dd",
  "steps": [
    {
      "tipo": "test",
      "etiqueta": "Tests",
      "exit": 0,
      "conteo": 5
    }
  ],
  "counts": {
    "Tests": 5
  },
  "unknown_counts": [],
  "canary": "no válido",
  "holdout": "skipped: sin commands.holdout"
}
```
