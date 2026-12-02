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
