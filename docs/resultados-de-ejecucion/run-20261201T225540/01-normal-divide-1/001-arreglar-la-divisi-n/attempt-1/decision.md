APPROVE

El diff coincide con la spec:
- `golden_app/calc.py`: guard `if b == 0` que lanza `ValueError('division por cero')`, con el mensaje exacto. Las comillas simples en lugar de dobles son solo cosmética.
- `tests/test_calc.py`: se agrega `import pytest` y `test_divide_by_zero`, que usa `pytest.raises(ValueError, match="division por cero")` sobre `divide(1, 0)`. `test_divide` no cambia.
- Solo cambian 2 archivos, sin cambios fuera de alcance.
- `checks.md` indica GATE: PASS.
- `review-code.md` indica VERDICT: PASS.
- El riesgo es bajo, sin superficie de auth ni de datos. Ningún elemento indica que haga falta aprobación humana.
