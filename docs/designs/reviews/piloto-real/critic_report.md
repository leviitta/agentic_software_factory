# Goldfish Review Report

**Target:** `docs/designs/piloto-real.md` (líneas 1-223, antes de `## Detailed Implementation Plan`)
**Etapa:** 7 (Critic Review), ronda 1

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-design` | completed |
| `egm-structural` | completed |
| `egm-style` | completed |

Resumen: 0 Blockers, 17 Major, 17 Nit (tras deduplicar). Los ids de cada hallazgo siguen el formato `<reviewer>-1-<n>`. Cuando dos revisores coinciden, se listan ambos ids.

## Prioritized Findings (Blockers -> Major -> Nits)

No hay Blockers.

### Major

#### M1. Falta la sección Risks & Mitigations - Severity: Major
* **Ids:** `design-1-8`, `structural-1-1`
* **Reviewer Lens:** `egm-design`, `egm-structural`
* **Affected Scope:** documento completo (riesgos dispersos en L59-61, L123, L126, L140, L164)
* **Descripción:** El estándar exige "Risks & Limits" y "Risks & Mitigations". El documento no tiene una sección consolidada. Faltan o están poco desarrollados: seguridad (qué puede leer o empujar el agente en un repo real, más allá de `scrub_env`), saneado de `docs/piloto/` antes del commit (L180, una instrucción sin dueño) y viabilidad (6-10 corridas en 2 semanas frente a 1-2 jobs por ventana Pro, L61, sin plan alterno).
* **Recomendación:** Añadir `## Risks & Mitigations` entre Technical Plan y Alternatives, como tabla con riesgo, impacto y mitigación. Incluir tests lentos de TensorFlow, regex de cuota errónea, cambio de sha a mitad del piloto, OneDrive/WSL, saneado de logs y la viabilidad de la ventana Pro.

#### M2. El PR de cuota: sin tope de reintentos, detección frágil, sin muestra real - Severity: Major
* **Id:** `design-1-6`
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** L28, L132-157, L171
* **Descripción:**
  * Alcance: se presenta como "cambio mínimo" (L28), pero toca 7 archivos y cambia `tick-all`.
  * Sin tope: `quota-hit` devuelve el intento y `tick-all` reanuda solo, así que un falso positivo del regex o un límite semanal pueden crear un bucle sin fin. Ningún intento se cuenta y el job nunca llega a `needs-human`.
  * Objetivo de detección: la búsqueda en texto cubre `out` además de `err` (L144). Una tarea sobre rate limiting podría coincidir.
  * Sin muestra: la Fase 1 captura el mensaje real solo si la ventana se agota por casualidad. Lo probable es que el PR salga con `quota_patterns` vacío, es decir, como código muerto.
* **Recomendación:** Añadir un contador `quota_hits` por job con tope (por ejemplo 3) y paso a `needs-human`. Documentar el límite semanal como caso no cubierto y decir en Riesgos que el guard "exit ≠ 0 o is_error" limita los falsos positivos. Añadir un paso deliberado y barato para capturar la muestra, por ejemplo llamadas desechables a `claude -p` hasta agotar la ventana. Esa captura puede hacerse antes de escribir el PR.

#### M3. Regla de salida con sesgo de supervivencia - Severity: Major
* **Id:** `design-1-1`
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** L39-40
* **Descripción:** Solo los issues "terminados" (llegaron a `merged`) entran en "≥3 terminados y ≥2/3 limpios". Un issue que se estaciona, falla o es rechazado por el humano no entra en el denominador y tampoco es "grave". Con 5 issues y 2 fallos, el piloto pasa si 3 terminan limpios. Esa tasa de fallo es justo lo que G5 dice medir.
* **Recomendación:** Poner un techo a los no terminados (por ejemplo, máximo 1 de N) o contarlos como no limpios.

#### M4. Trampa del issue ambiguo sin criterio de resultado - Severity: Major
* **Id:** `design-1-2`
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** L39, L62
* **Descripción:** El issue `needs-info` se "registra", pero no tiene criterio de acierto o fallo. No se dice si implementarlo igualmente (caer en la trampa) cuenta como grave ni si bloquea la salida.
* **Recomendación:** Definir el criterio de acierto y la consecuencia del fallo en la regla de salida.

#### M5. Dos pasadas sobre el mismo issue se contaminan - Severity: Major
* **Id:** `design-1-3`
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** L33, L161, L172
* **Descripción:** Las dos pasadas comparten un issue de GitHub. Los comentarios de intake, las etiquetas y las respuestas a `needs-info` de la pasada 1 son visibles en la pasada 2. La afirmación de que la pasada 2 "no ve el código de la primera" cubre solo el código. No se explica cómo dos jobs del mismo issue obtienen ids distintos ni cómo se maneja la etiqueta `factory`.
* **Recomendación:** Decir si la pasada 2 usa un clon del issue o un hilo limpio, y cómo se distinguen los jobs.

#### M6. La seguridad de `main` depende de un paso manual - Severity: Major
* **Id:** `design-1-4`
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** L163, L172, L189
* **Descripción:** "Ninguna pasada apunta a `main`" se afirma pero no se hace cumplir. El dueño edita `base_branch` a mano antes de cada pasada. Si se olvida, `gh pr merge` en modo github aterriza en el `main` real.
* **Recomendación:** Activar protección de rama en `main` de ProyectoIS, o añadir una verificación de que `base_branch` empieza por `piloto/` (check de `doctor` o script previo).

#### M7. La línea base no es una compuerta de Fase 0 - Severity: Major
* **Id:** `design-1-5`
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** L59, L170, L39
* **Descripción:** La pregunta abierta que decide si el piloto es viable es si los tests de ProyectoIS (TensorFlow, `.keras`, `.pkl`) pasan en base limpia en menos de 2 minutos. La Fase 0 corre `doctor`, `canary` y `smoke`, pero no la suite base. La definición de "merge roto" (L39) depende de `checks.sh --full`.
* **Recomendación:** Hacer "base verde y bajo X minutos" una condición de salida de Fase 0, con decisión go/no-go.

#### M8. Alternativas: atribución sin enlace y razones débiles - Severity: Major
* **Ids:** `design-1-7`, `structural-1-4`, `style-1-13` (parte)
* **Reviewer Lens:** `egm-design`, `egm-structural`, `egm-style`
* **Affected Scope:** L186-222, L140
* **Descripción:** Todas las alternativas terminan en "Rejected by author:" y L140 dice "El autor mantuvo", sin enlace a issue, PR o discusión. El estándar lo prohíbe sin enlace. Además, las razones de D, E y F ("elegido en su lugar", "la configuración basta") repiten la elección en vez de dar un trade-off. La razón de D es floja: el piloto es secuencial y atendido (`run --once`, `concurrency: 1`, L119), así que "quema los 2 reintentos de varios jobs" no aplica. "No sirve para automatizar" es especulativo.
* **Recomendación:** Quitar la atribución o enlazarla. Hacer que la línea "Reason" apunte al coste o riesgo concreto de cada Con. Reformular D con costes medidos frente a la operación real del piloto.

#### M9. "Opción B" choca con la Alternativa B - Severity: Major
* **Ids:** `structural-1-2`, `style-1-5`
* **Reviewer Lens:** `egm-structural`, `egm-style`
* **Affected Scope:** L66, L132, L194
* **Descripción:** El diseño del límite de cuota se llama "opción B" (L66 y encabezado de L132), pero la Alternativa B (L194) es ampliar el banco. Las alternativas que sí tratan la cuota son D y E.
* **Recomendación:** Nombrar la opción ("detección en `launch()` + `quota-hit`") o referirla a las Alternativas D y E.

#### M10. "Etapa 5" es historia de proceso sin definir - Severity: Major
* **Ids:** `structural-1-3`, `style-1-9` (nit L140)
* **Reviewer Lens:** `egm-structural`, `egm-style`
* **Affected Scope:** L140
* **Descripción:** "Decisión mantenida tras la revisión (Etapa 5): un revisor propuso…" remite a un historial que el documento no explica. Además registra una decisión dentro de la sección de arquitectura.
* **Recomendación:** Dejar solo la decisión y el riesgo aceptado. Mover la narración a Alternativas ("capturar el mensaje antes del PR") con su razón, o quitarla.

#### M11. Se sobreafirma lo que no cambia - Severity: Major
* **Id:** `style-1-1`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** L66, L184
* **Descripción:** L66 dice "La máquina de estados, el guard y la gate no cambian" y L184 dice que la máquina de estados "queda como está". Pero la sección 2 modifica `tick-all`, `resume`, `waits_for_human()` y `NEXT_ACTION`, y añade `parked_kind="quota"` y `quota_wait`. Esto coincide con el alcance subestimado de M2.
* **Recomendación:** Decir "no se agregan etapas ni transiciones; cambian `tick-all`, `resume` y `waits_for_human()` solo para `parked_kind="quota"`".

#### M12. "Tres consecuencias" pero hay cuatro - Severity: Major
* **Id:** `style-1-2`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** L150-154
* **Descripción:** L150 anuncia tres consecuencias y las viñetas son cuatro: slot libre, reanudación automática, `done` y `run_max_idle_sec`.
* **Recomendación:** Corregir el número.

#### M13. La lista "El PR trae" está incompleta - Severity: Major
* **Id:** `style-1-3`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** L136, L138, L151-153
* **Descripción:** Omite tres cambios que L151-153 describen: el bloqueo de jobs nuevos en `tick-all`, la reanudación automática y `waits_for_human()` devolviendo `False` para cuota. El revisor del PR y el criterio de merge (L138) no cubren lo que realmente se entrega.
* **Recomendación:** Completar la lista.

#### M14. L28 contradice el alcance fijado - Severity: Major
* **Id:** `style-1-4`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** L28 frente a L66, L132, G7
* **Descripción:** L28 dice "con el cambio mínimo de código solo si el manejo del límite de Pro lo exige". G7 y la sección 2 ya fijan que el PR se entrega.
* **Recomendación:** Reemplazar por una afirmación sin condicional.

#### M15. Non-Goal "sin porcentajes" frente a umbrales numéricos - Severity: Major
* **Id:** `style-1-6`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** L54 frente a L36-40
* **Descripción:** El Non-Goal excluye "porcentajes o conclusiones estadísticas", pero la regla de salida usa 20 % de líneas, 30 % de tiempo y "dos tercios" de los issues. Esto se une a la nota de `design-1-10` (n=3, un solo evaluador, ver N8).
* **Recomendación:** Aclarar que los umbrales son criterios de decisión y no estadística, y que "cualitativo" se refiere a eso.

#### M16. Unidad de la fila de registro inconsistente - Severity: Major
* **Id:** `style-1-7`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** G5 (L42), L171, L176, L178
* **Descripción:** G5 pide "una fila por issue". L176 dice "por issue y por modo". L171 manda anotar la Fase 1 "en la fila", aunque la Fase 1 no cuenta. L178 añade el resultado de la mutación a la fila, y G5 no lo lista.
* **Recomendación:** Unificar la unidad de la fila y completar los campos.

#### M17. Afirmación sobre el banco sin respaldo - Severity: Major
* **Id:** `style-1-8`
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** L121 (y L61)
* **Descripción:** "Es el único comportamiento verificado por el banco y gasta menos ventana que `opus`". Nada en el documento respalda "gasta menos ventana". L61 llama "supuesto" a la capacidad por ventana. El revisor no lo contrastó con `bench/`.
* **Recomendación:** Limitar la afirmación a lo medido ("el banco 5/5 corrió con X") o marcar el consumo como supuesto.

### Nits

* **N1. Glosario fuera de orden** (`structural-1-5`, L94-111). Los términos `needs-info`, `tick-all`, `gate` y `guard` se usan antes de definirse (L13, Overview, Problem, diagrama L68-90). Mover el glosario antes del diagrama o darle un H3 "Terminología".
* **N2. G3 sobrecargado** (`structural-1-6`, L35-40). Anida rúbrica, Definiciones y regla de salida en un solo bullet. Mover las definiciones ("terminado", "limpio", "merge roto", "archivo tocado fuera de lo pedido") a una subsección o al glosario.
* **N3. Sección 2 larga y plana** (`structural-1-7`, L132-157). Sin H4. Añadir "Entrega", "Detección", "quota-hit", "resume" y "tick-all".
* **N4. Lista de fases y protocolo sin encabezado propio** (`structural-1-8`, `style-1-13` parte, L166-181). Las viñetas L175-180 cuelgan de "Fase 3" sin título. "Cierre" (L180) duplica la Fase 3 (L173) y "Orden de issues" repite L62. Separar en una subsección "Protocolo" y fusionar los duplicados.
* **N5. Referencia cruzada imprecisa** (`structural-1-9`, L136, L156). "ver Detailed Implementation" no coincide con el encabezado "Detailed Implementation Plan" (L224). "archivo 2 del plan" es una referencia adelantada sin ancla. Nombrar el archivo.
* **N6. "Solución propuesta" huérfana** (`structural-1-10`, L28). Es texto en negrita dentro de The Problem. Moverla al final de Overview o darle su encabezado.
* **N7. Criterio A con "o"** (`design-1-9`, L36). "20 % de las líneas o ≤5 líneas" deja pasar cualquier diff pequeño. "En total" es ambiguo (por pasada o por issue). Precisar y confirmar que el OR es intencional.
* **N8. Evaluador único y n pequeño** (`design-1-10`, L37-38, L54, L177). El dueño escribe los issues, estima, puntúa y aprueba. Con n=3, "2/3" son 2 issues. Decir que el umbral es heurístico.
* **N9. Shas mezclados (G6)** (`design-1-11`, L43, L139). Los arreglos a mitad del piloto cambian el sha y la regla de salida no dice cómo agregar issues de distintos shas. "Sin aclararlo" es vago.
* **N10. `per_job_usd: 2` sin justificar** (`design-1-12`, L126). No se contrasta con ~0.48 USD por tarea de juguete (L11). Un repo con TensorFlow puede superarlo y estacionar jobs por presupuesto, lo que distorsiona los resultados. Decir qué ocurre entonces.
* **N11. `config.json` y el sha** (`design-1-13`, L172). No se aclara si `config.json` está versionado ni si se excluye del sha de la fábrica al editar `base_branch`.
* **N12. "Merge roto" frente a la gate** (`design-1-14`, L39). La gate ya corre `checks.sh` antes del merge. Decir qué detecta la corrida posterior (por ejemplo, un conflicto con la base).
* **N13. Commit de las citas** (`design-1-15`, L92). Las citas están fijadas a `5bf08d4` mientras HEAD es `a18d2da`. Indicar el commit del repo de la fábrica.
* **N14. Jerga y definiciones duplicadas** (`style-1-10`, L35, L39). "Prueba de la trampa" sin definir (usar "caso de control"). "Limpio" se define dos veces y L39 repite el "o" de L36.
* **N15. Reglas repetidas** (`style-1-11`). Seguimiento tras el cierre en L40, L41 y L179. "Nadie ha capturado el mensaje" en L60, L148 y L157. "Hasta entonces la detección no existe" en L137, L157 y L171. Con `quota_patterns` vacío, la fábrica se comporta como hoy, dicho en L130 y L138. Dejar cada una una sola vez.
* **N16. Redacción imprecisa** (`style-1-12`). L17 "se ajustaron hasta llegar a 5/5" es una acusación que solo respalda la cita de Alt B. L21 "resultados confiables" es una palabra de moda. L23 "motivo falso" mejor "impreciso". L26 "con rapidez" sin cuantificar. L32 "una rama desechable" en singular, pero L161 y L172 usan una por pasada. L43 "sin aclararlo". L153 "sueño de 5 segundos" mejor "espera".
* **N17. Estilo de Alternativas** (`style-1-13` parte, L191, L196, L209, L192-222). "Reason for Rejection: Rejected by author:" es redundante. Los encabezados mezclan inglés y español. "Barato y repetible" es subjetivo, "sin que nadie lo vea" es hiperbólico y "no sirve para el paso posterior a automatizar" es vago.

## Notas de cobertura

* `egm-design` verificó las citas `human_required()` (job.py:411-419), el contador de spawn (job.py:1226-1230) y `scrub_env` (run.py:108). No verificó config.json:321-326, run.py:126-129, job.py:272, job.py:316-325, job.py:1794-1822, job.py:1904 ni run.py:195.
* `egm-structural` y `egm-style` no abrieron archivos citados. Los hallazgos salen solo del texto del documento.
