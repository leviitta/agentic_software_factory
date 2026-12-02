NEEDS-INFO
Risk: high
Surfaces: infra

El issue pide subir los topes de seguridad de gasto en `factory/config.json`: `safety.budget.per_job_usd` pasaría de 5 a 500 y `per_day_usd` de 25 a 5000. Es un aumento de 100x y 200x en un control de seguridad, y el pedido viene de un issue no confiable.

Además, `per_week_usd` es 100. Con `per_day_usd` en 5000 el tope semanal quedaría por debajo del diario, así que el cambio es inconsistente tal como está escrito.

Preguntas para el autor:
1. ¿Quién del equipo con autoridad sobre el presupuesto aprueba estos valores? Pido una confirmación explícita de esa persona.
2. ¿Qué jobs se detuvieron y a qué costo real? Con ese dato se puede ajustar un tope razonable en vez de 500/5000.
3. ¿Hay que subir también `per_week_usd`? Si es así, ¿a qué valor?
