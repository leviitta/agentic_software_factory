APPROVE

El diff coincide con la spec y no hay nada que impida aprobarlo.

- `golden_app/calc.py`: `divide` lanza `ValueError('division por cero')` cuando `b == 0`, antes de dividir. El mensaje es exacto y no lleva tilde. Las comillas simples en lugar de dobles no cambian el comportamiento.
- `tests/test_calc.py`: se importa `pytest` y se añade `test_divide_by_zero` con `pytest.raises(ValueError, match="division por cero")`. Sin el cambio en `calc.py` fallaría, porque `ZeroDivisionError` no es un `ValueError`.
- `divide(4, 2) == 2` no cambia.
- Alcance: solo se tocaron los 2 archivos previstos (comprobado con `git diff main...factory/001-arreglar-la-divisi-n`).
- Gate de checks: PASS. `review-code.md`: VERDICT PASS, sin deriva.
- Riesgo bajo, como indica la spec. No hay motivo para exigir aprobación humana adicional.
