ACCEPT
Risk: low
Surfaces: backend, tests

Cambio acotado: `golden_app.calc.divide` debe lanzar `ValueError("division por cero")` cuando `b == 0`, y se agrega un test en `tests/test_calc.py`. No hay GRAPH_REPORT disponible; el alcance es una sola función y su test.
