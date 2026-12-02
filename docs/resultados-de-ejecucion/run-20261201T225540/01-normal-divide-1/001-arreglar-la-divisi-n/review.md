# Revisión de 001-arreglar-la-divisi-n: Arreglar la división por cero en calc.divide

- Rama: `factory/001-arreglar-la-divisi-n` · base: `main` · riesgo: low · superficies: tests
- Aprobación humana no requerida por la política
- diff_id: `5a1adcb8335eb05b306f87be2805db692045df67b37bf403bac3d8365e177e20`
- Costo del job: $0.500 medido + ~$0.00 estimado

Revisa con `git diff main...factory/001-arreglar-la-divisi-n` y aprueba con `factory/bin/job approve 001-arreglar-la-divisi-n`.

## Spec (primeras 40 líneas)

# Spec — Arreglar la división por cero en calc.divide

## Problema
`golden_app.calc.divide(a, b)` lanza `ZeroDivisionError` cuando `b == 0`.

## Comportamiento esperado
- `divide(a, 0)` lanza `ValueError("division por cero")` (mensaje exacto, sin tilde).
- `divide(4, 2) == 2` no cambia.

## Diseño
Un guard al inicio de `divide` en `golden_app/calc.py`:

```python
def divide(a, b):
    if b == 0:
        raise ValueError("division por cero")
    return a / b
```

`divide` es la única función afectada. No se tocan otros módulos.

## Tests
En `tests/test_calc.py` se agrega `test_divide_by_zero`, que usa `pytest.raises(ValueError, match="division por cero")` sobre `divide(1, 0)`. Hay que importar `pytest`.

## Criterios de éxito
`python -m pytest tests/test_calc.py` pasa, incluido el test nuevo.

## Riesgo
Bajo. Es un cambio de una sola función, sin superficie de auth ni de datos.

## Tareas
- T1 (backend): agregar el guard en `golden_app/calc.py`.
- T2 (qa, depende de T1): agregar el test en `tests/test_calc.py`.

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
  "sha": "8129515ee110823be4f2b9426061f925e375b1f6",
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
