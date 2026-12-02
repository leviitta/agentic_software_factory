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
