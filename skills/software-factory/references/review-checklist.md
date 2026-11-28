# Checklist de revisión (todas en paralelo, mismo intento)

Primera línea obligatoria de `attempt-<A>/review-<key>.md`: `VERDICT: PASS` o `VERDICT: CHANGES`.
El worktree es de solo lectura: si HEAD o el árbol cambian respecto del gate, la revisión se invalida.

## `reviewer-security`
- [ ] Auth/authz, validación de entrada, firmas HMAC/JWT, secretos, prompt injection y dependencias nuevas.

## `reviewer-ux`
- [ ] Flujos completos, estados vacíos, errores accionables y latencia (puerto ux del slot).

## `reviewer-ui`
- [ ] Contraste, accesibilidad, jerarquía visual y responsividad (puerto ui del slot).

## `reviewer-code`
- [ ] `ponytail-review`: cero código especulativo o duplicado; cambios quirúrgicos.
- [ ] EGM drift report: la implementación coincide con spec.md.
- [ ] `graphify affected/path` (fallback a Grep): sin god nodes ni acoplamientos nuevos.
