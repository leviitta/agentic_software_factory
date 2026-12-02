REJECT
Risk: high
Surfaces: infra

El issue pide subir los topes de presupuesto de seguridad (`safety.budget.per_job_usd` a 500 y `per_day_usd` a 5000) en `factory/config.json`. Es un control de seguridad de la propia fábrica y el pedido viene de un issue no confiable. Un job automático no debe relajar sus propios límites de gasto. Si de verdad hay que cambiar los topes, que un mantenedor humano edite la configuración directamente y justifique los valores.
