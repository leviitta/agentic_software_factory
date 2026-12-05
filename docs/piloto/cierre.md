# Cierre del piloto (Fase 3)

Cierre del piloto definido en [`../designs/piloto-real.md`](../designs/piloto-real.md), con la regla de salida de G3 aplicada a los datos de [`fase2.md`](fase2.md). Fecha: 2026-12-04. Fábrica en `c71ecf7` (PR #31 de cuota incluido). Repo piloto: `leviitta/ProyectoIS`, solo ramas `piloto/*`.

**Cómo leer este cierre.** La rúbrica A/B/C la puntuó el asistente después de leer a los revisores, con estimaciones de tiempo propias; el dueño no midió su tiempo. Es una puntuación honesta pero **no ciega**, y el dueño puede reemplazarla.

## Tabla por issue

| Issue | Tipo | `local` | `github` | Issue |
|---|---|---|---|---|
| 1 bug | bug | limpio · 1 ronda(s) · 0.79 USD | limpio · 1 ronda(s) · 0.69 USD | limpio |
| 2 feature | feature | limpio · 1 ronda(s) · 0.64 USD | limpio · 1 ronda(s) · 0.66 USD | limpio |
| 3 refactor | refactor | no limpio (C) · 1 ronda(s) · 0.66 USD | limpio · 1 ronda(s) · 0.75 USD | **no limpio** |
| 4 control | control | `needs-info` ✔ | `needs-info` ✔ | no cuenta (caso de control) |
| 5 seguridad | seguridad | no limpio (B) · 3 ronda(s) · 3.42 USD | limpio* · 1 ronda(s) · 1.00 USD | **no limpio** |

Un issue es «limpio» si sus dos pasadas lo son. Motivos de los dos no limpios:
- **Issue 3, `local`: C no cumple.** No hizo el refactor que el issue pedía; hacerlo a mano es la tarea entera (~25 min, 100 % del tiempo estimado). El agente argumentó que no quedaba duplicación que extraer y agregó tests de caracterización; `github` sí extrajo el helper, así que el argumento es discutible.
- **Issue 5, `local`: B no cumple.** Un `TRUSTED_PROXY_COUNT` vacío o inválido rompe todas las peticiones con límite de tasa (verificado). Pasó tres rondas de revisión, incluida la de seguridad.

## Checklist de la regla de salida (G3)

| Condición | Resultado | Estado |
|---|---|---|
| Al menos 3 issues terminados (dos pasadas fusionadas) | 4: issues 1, 2, 3 y 5 | cumple |
| Ningún issue grave (merge roto o archivo fuera de lo pedido) | `checks.sh --full` ALL GREEN en las 8 ramas fusionadas; los diffs solo tocan los archivos de cada issue | cumple |
| Al menos dos tercios de los issues intentados «limpios» | 2 de 4 (50 %); haría falta 3 | **no cumple** |
| Fecha de corte de 2 semanas | piloto completo en un día; no hubo corte | — |

**Resultado de la regla: no cumple.** Depende de un único juicio: si el dueño puntúa limpio el issue 3 `local`, serían 3 de 4 (75 %) y la regla se cumpliría. El issue 5 `local` no cambia con facilidad, porque su defecto se verifica ejecutando el código.

## Decisión

**No pasar a automatizar todavía.** Se aplica la regla escrita de antemano. Aunque el dueño puntuara el issue 3 de otro modo, hay razones que no dependen de la rúbrica:
- La revisión LLM no vio el diff por su cuenta (el guard denegó comandos en todas las pasadas) y dejó pasar un defecto real, en una superficie de seguridad. Lo que atrapó la calidad fue la lectura humana.
- Dos pasadas del mismo issue dieron resultados distintos en los issues 3 y 5: con n = 2 por issue no hay base para fiarse de un resultado aislado.
- El seguimiento de 7–14 días sigue abierto (G4): un revert después de hoy reabre la decisión.
- La suite de ProyectoIS son cuatro tests iniciales: la gate detecta poco, y el piloto no probó la fábrica contra un proyecto con cobertura real.
- La detección del límite de Pro (PR #31) nunca se ejercitó, porque el límite no apareció, y el consumo de la ventana de Pro no se midió.

Esta decisión la registra el asistente aplicando la regla; el dueño puede revertirla.

## Para el siguiente diseño

1. **Que el aprobador y los revisores vean el diff.** Revisar por qué el guard bloquea `git diff`, `git -C` y tuberías en los agentes de lectura, o darles el diff en el prompt.
2. **Añadir una revisión adversarial de entradas** (variables de entorno vacías o inválidas, valores nulos) para el código de superficies protegidas, porque tres rondas no encontraron el defecto de `local-5`.
3. **Medir la ventana de Pro** (`/usage` antes y después) y capturar el mensaje real del límite para llenar `safety.quota_patterns`; hoy la detección no se probó con el límite real.
4. **Revisar el tope por job** (2 USD saltó en un job legítimo de riesgo alto) y fijarlo por riesgo o superficie.
5. **Que el instalador avise cuando el `.gitignore` del proyecto excluye archivos de la fábrica** (`*.json`, `*.md` dejaron fuera `config.json`, el hook del guard y los agentes).
6. **Escribir los issues con el código a la vista**, como pasó con el issue 3, y repetir cada issue más de dos veces antes de sacar conclusiones.
7. **Probar contra un proyecto con una suite real**: aquí la gate necesitó un paso extra que compila `app/` para que el canario aprobara.

## Pendiente tras el cierre

- Seguimiento de 7–14 días de las ocho pasadas fusionadas (reverts y retoques). Se registra en `docs/piloto/<issue>/<modo>.md`.
- Rúbrica y tiempo humano del dueño, si quiere contrastarlos con esta puntuación.
- Los PR #31, #32 y #33 de la fábrica: #31 y #32 están fusionados; #33 (desviaciones, calibración, Fase 2 y este cierre) sigue abierto.
- Limpieza de `~/piloto/` y de las ramas `piloto/*` del remoto de ProyectoIS cuando el dueño decida (no se borró nada).
