VERDICT: PASS

- Diff matches spec: `divide` raises `ValueError('division por cero')` when `b == 0`. Message exact, no accent. Quote style differs from the spec (single vs double) but behaves the same.
- New `test_divide_by_zero` uses `pytest.raises(..., match=...)` and imports pytest. It would fail without the change, because `ZeroDivisionError` is not a `ValueError`.
- `divide(4, 2) == 2` is unchanged.
- Gate: PASS.
- EGM drift: none. Only the 2 files in scope changed, with no new god nodes or redundant code.
