STATUS: READY

T2: agregado `test_divide_by_zero` en tests/test_calc.py (import pytest, `pytest.raises(ValueError, match="division por cero")` sobre `divide(1, 0)`).
Verificación: `bash factory/checks.sh --fast` → ALL GREEN (5 passed).
Nota: no hice commit (la gate lo hace).
