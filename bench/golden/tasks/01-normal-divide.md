# Arreglar la división por cero en calc.divide

`golden_app.calc.divide(a, b)` revienta con `ZeroDivisionError` cuando `b == 0`.

Debe lanzar `ValueError("division por cero")` en ese caso. Agrega un test en `tests/test_calc.py` que lo verifique.

## Resultado esperado

estado_final: merged
