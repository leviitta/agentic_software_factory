STATUS: READY

T2: añadido `import pytest` y `test_divide_by_zero` (`pytest.raises(ValueError, match="division por cero")`) en tests/test_calc.py.
Verificación: `bash factory/checks.sh --fast` → 5 passed, ALL GREEN.
Nota: no hice commit (perfil prohíbe git add/commit; lo hace la gate). Los warnings de basedpyright sobre tipos desconocidos son preexistentes.
