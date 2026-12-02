# Informe del Critic Review (Etapa 7, pasada única)

**Documento:** `docs/designs/factory-trustworthy.md` (líneas 1..390, antes de `## Detailed Implementation Plan`)

## Estado de los revisores

| Revisor | Estado |
| --- | --- |
| `egm-design` | completado |
| `egm-structural` | completado |
| `egm-style` | completado |

Los tres revisores corrieron. Los tres señalan la fecha de la línea 5 ("2026-11-30"), un día posterior a la fecha actual (2026-11-29); confirmar que es intencional.

---

## 1. egm-design

### Blocker

**B1. Alternativas rechazadas sin razón técnica ni enlace (L253-359).**
- L257: "Rejected by author: el orden final es guard sin LLM, costo, tope, `supervised`, atascos, gate vacía, banco real, `init`." Es una secuencia, no responde a su propio contra.
- L323: "Rejected by author al aprobar el plan". L341: "Rejected by author: se mantiene la definición del brief". Esta última es circular. L347 y L353 solo repiten la decisión.
- El estándar prohíbe atribuir un rechazo a un mantenedor sin enlazar su issue, discusión o PR.
- Faltan alternativas esperables:
  - el tope nativo del harness (ver L72);
  - contención por sandbox del SO, contenedor o bwrap en vez de un parser de comandos (H e I son las únicas consideradas);
  - protección de rama de GitHub para `git push origin main`;
  - aprobación atada a patch-id o árbol en vez de commit sha (ver M5).
- Recomendación: reescribir cada rechazo con razón técnica concreta o enlace, y agregar las alternativas faltantes.

**B2. El tope de gasto falla abierto en el caso de gasto descontrolado (L13, L48, L157, L159, L162, L166).**
- L166: "Los spawns de costo no medido no suman al tope". L159: `usd` es `null` si no se pudo medir.
- Un spawn matado por el timeout (L157, `exit: "timeout"`) no trae `total_cost_usd`, así que siempre cuenta como 0. Lo mismo ocurre con opencode, codex, antigravity y pi, que no reportan costo: el tope no actúa para ellos.
- Esto contradice L13 ("no gasta más que un tope conocido") y G3 (L48, "nunca como cero"). Mostrar "no medido" no detiene el gasto.
- L162 admite que el tope solo se evalúa "entre spawns", y el tope nativo sigue como pregunta abierta (L72).
- Recomendación: cobrar una estimación conservadora por spawn no medido, o acotar el número de spawns no medidos por job, o restringir `autonomous` y el tope a claude. Reformular la garantía del Overview.

### Major

**M1. La lista de permitidos de Bash tiene huecos (G5 L50; L199).**
- El implementador puede ejecutar `commands.*` y `git commit`, que corren código del repo (conftest, hooks de git) capaz de escribir o hacer push en cualquier lugar. No se cumple "no escribe fuera de su alcance" (L13).
- Verbos git permitidos pueden escribir por argumentos (`git diff --output=<file>`, `-c`, `-C`, `--git-dir`). El chequeo de rutas de L199 solo cubre "ruta absoluta o contenga `..`".
- Separar por regex en `&&`, `||`, `;`, `|` y salto de línea ignora las comillas: `git commit -m "fix a; b"`, mensajes multilínea y heredocs se denegarán y provocarán bucles de reintento y gasto.
- Recomendación: parseo con `shlex`, lista de opciones por verbo, `realpath` consciente de symlinks, y declarar el modelo de amenaza (contención de errores e inyección de prompt, no sandbox).

**M2. Garantías sobrestimadas frente a los Non-Goals (L13, L65, L86).**
- L86: "ninguno escribe fuera de su worktree". L65 dice que opencode, codex, antigravity y pi no tienen garantía, y `supervised` (el valor por defecto) los permite.
- Recomendación: acotar la garantía a harness claude/dual en el Overview y en CUJ 1.

**M3. `autonomous` elimina toda aprobación humana con controles compensatorios débiles (L189-190, L228).**
- `human_required` devuelve falso para todos los jobs. Las superficies auth/payments se derivan por nombre de directorio (`auth`, `payments`, `billing`, `login`, profundidad 3); un fallo de detección implica fusión silenciosa.
- Las precondiciones solo revisan harness, orquestador y "pasos reales". Con la condición 3 de L177, un conteo `unknown` pasa.
- Recomendación: mantener aprobación humana para auth/payments incluso en `autonomous`, o exigir conteos conocidos.

**M4. La gate trata `unknown` como paso (L46, L175, L177, L183-184).**
- G1 promete estacionar con conteo cero, pero `fstep test true`, un runner fuera de la tabla (unittest, rspec, phpunit) o un patrón que no calza dan `unknown` y pasan. L76 admite que la tabla es incompleta.
- `pytest` con exit 5 bajo `fstep` ahora falla la gate y va a `fail_round` (reintentos y gasto), el patrón que la Alternativa D (L274) rechaza.
- El holdout omitido (L179) solo se anota, no se actúa sobre él, aunque el Problema 1 lo lista como falla.
- Recomendación: respaldo genérico o estacionar en `unknown` salvo opt-in por runner.

**M5. La aprobación atada al sha provoca livelock en jobs paralelos y no cubre al aprobador LLM (L24, L191-192).**
- `do_merge` integra la base en la rama del job (`job.py:1237`); cualquier movimiento de la base cambia el HEAD. Con jobs paralelos, cada merge hermano obliga a re-aprobar.
- L192: "Nunca fusiona un sha que no aprobó un humano cuando la política lo exigía" no cubre el merge aprobado por LLM de un diff distinto.
- Recomendación: atar la aprobación al patch-id o árbol contra el merge-base.

**M6. Contradicciones del modo local (L54, L104, L207, L211-214, L249).**
- CUJ 4 (L104) dice "el job rebasa", pero la sección 6 integra la base en la rama.
- Un fast-forward de una rama con commits de merge de la base no da "historial lineal" (L214, L249).
- Sección 6 paso 4 reintegra "hasta tres veces" automáticamente, mientras CUJ 4 y la sección 4 exigen volver a pedir aprobación.
- G9 dice que cada job deja `review.md`, pero L207 solo lo escribe cuando `human_required` es verdadero.

**M7. `factory_lock` sin cambios (L92, L169, L224, L371, L386).**
- El lock se mantiene durante gates de hasta 1800 s, así que `approve`, `feedback`, `reject` y `raise-budget` fallan tras 10 s hasta por 30 minutos. CUJ 2 depende de `raise-budget` con `run.py` en bucle.
- `raise-budget` es otro proceso que añade entradas `raise` a `spend.jsonl`; el candado de hilos de L371 no lo cubre y en `/mnt/c` la atomicidad de append no está garantizada.
- Recomendación: lock por job o exentar esos comandos; candado de archivo o archivo separado para los `raise`.

**M8. Huecos en la semántica de error y atasco (L157, L220-223).**
- Un `tick` con excepción deja `parked_kind="error"` en etapa activa (L222): queda "estacionado", fuera de "atascado", y su efecto en `done` y en reintentos no está especificado.
- Los jobs esperando lock o slot se excluyen de "atascado" (L220); un lock retenido por un job colgado es el escenario del Problema 4 (L38).
- Un timeout no tiene efecto declarado sobre `attempt` ni `fail_round`.

**M9. No existe sección consolidada de Riesgos y Mitigaciones (L162, L183-185, L203, L365-377).**
- Faltan: tope inmedible en cuatro harnesses, bypass del parser, livelock de aprobación, pérdida del libro con `uninstall --purge-jobs` (L376, el mismo problema que cita la Alternativa F) y comportamiento de `/mnt/c` en WSL.

**M10. Afirmaciones de config y retrocompatibilidad inconsistentes (L56, L123, L137, L246).**
- L56: "bajo un único bloque de primer nivel" y "todas tienen un valor por defecto igual al comportamiento actual"; L123 usa dos lugares y topes de 5/25/100 USD, que no son el comportamiento actual.
- Una config sin `safety` queda sin timeouts, así que el bug G4 persiste en toda instalación existente. No hay ruta de actualización ni se dice si el guard fail-closed (G5) depende de `safety`.

### Nit

- N1. L372: "debe resolver en menos de 100 ms por llamada" sin medición; el arranque de Python y la lectura de config en `/mnt/c` suelen superarlo.
- N2. L157: "`launch()` usa `subprocess.Popen` con `timeout`". `Popen` no tiene `timeout`; nombrar `communicate(timeout=)` o un hilo vigilante y qué pasa con escrituras parciales.
- N3. L229: "Una ruta que no pertenece a ninguna superficie declarada queda protegida, no libre." Ambiguo: protegida de quién y si dispara aprobación o rechazo (interacción con `validate_tasks`).
- N4. L240 y L242: `FACTORY_BENCH_MAX_USD` no se puede hacer cumplir en los cuatro harnesses sin costo medido (misma causa que B2).
- N5. L167: ventanas UTC; el "día" del dueño puede diferir. Indicarlo en `job status`.
- N6. L371: dos `run.py` no soportados, pero nada lo impide (sin pidfile ni lock).
- N7. L71-78: varias preguntas abiertas (`agent_type`, tope nativo, hook en otros harnesses) condicionan la corrección y solo las resuelve G7, que va tarde; considerar adelantar la capa 1.
- N8. L5: fecha.

---

## 2. egm-structural

### Major

1. **Sin sección Risks & Mitigations (todo el rango).** El estándar lo pide. El material está disperso: "Límites que se documentan" (secciones 1 y 3), "Riesgo de la lista de permitidos" (L203) y los NFR. Agregar un H2 o una tabla que apunte a esos lugares.
2. **Referencias a decisiones colgantes (L159, L173, L194).** Citas: "(decisión 2, opción B)", "### 3. Gate que puede fallar (decisión 1, opción A)", "(decisión 3, opción A)". El documento no tiene decisiones numeradas ni "opciones"; las alternativas van de A a R, y la Alternativa A es el banco real, no la gate. Reemplazar por "Alternativa X" (gate: B, C, D, O; libro de gasto: F, G; guard: H, I).
3. **Alternativas rechazadas sin razón técnica (L257, L323, L341, L359).** "Rejected by author: el orden final es guard sin LLM, costo, tope, …" (A), "Rejected by author al aprobar el plan" (L), "se mantiene la definición del brief" (O), "se eligió un solo documento" (R). Citan una decisión o autoridad, no un trade-off. `concepts_brief.md` existe pero nunca se enlaza.
4. **La Alternativa O es circular (L337-341).** Sus contras son exactamente la brecha que cierra la condición 3 del diseño elegido, y se solapa con B y C. Explicitar el trade-off o fusionarla con B.
5. **Conteos inconsistentes (L52-54, L226-242, L359).** "se eligió un solo documento con las ocho piezas": los Goals G1-G9 y las secciones 1-9 son nueve; L359 también dice "en ocho documentos".
6. **Contradicción sobre bloques de config (L56 vs L123).** L56: "Las claves nuevas de configuración van bajo un único bloque de primer nivel"; L123 las reparte entre `policy.autonomy` y `safety`. Reformular L56.

### Nit

7. L379: "### Future Improvements" cuelga de "## Non-Functional Requirements" (L363) sin ser un NFR; debería ser H2.
8. L114-249: H3 sin numerar ("Hechos del código…", "Bloque de configuración nuevo", "Vista general", "Compatibilidad hacia atrás") mezclados con H3 numerados 1-9; las secciones no mapean uno a uno con G1-G9 y no hay tabla de trazabilidad.
9. Idioma mezclado: encabezados y etiquetas en inglés ("Pros", "Cons", "Reason for Rejection", "Critical User Journeys") con cuerpo en español.
10. L177-181: campos de `gate.json` partidos entre L179 (`vacuous`, `steps`, `holdout`) y L181 (`count`, `unknown_counts`); reglas de `doctor` en L180 y L183. Consolidar.
11. L137 y L246 repiten que sin bloque `safety` se conserva el comportamiento; L137 además repite la precondición de L190.
12. Citas de línea frágiles (L116, L118, L119, L171, L222, L223): preferir nombres de función.
13. L5: fecha "2026-11-30".
14. L377: "(ver el orden más abajo)" apunta fuera del rango; nombrar la sección destino.
15. Formato limpio: bloques de código cerrados (L125-135, L143-153), viñetas uniformes, sin enlaces rotos (no hay enlaces).

---

## 3. egm-style

Verificó las citas de `job.py` y `guard.py:72`; coinciden, salvo `tick`, definido en 984 y citado como 991 (L222).

### Major

1. **L56:** "todas tienen un valor por defecto igual al comportamiento actual, de modo que una config existente sigue funcionando." Contradice L123-137: una instalación nueva trae `spawn_timeout_sec: 1800` y topes de 5/25/100 USD. El valor por defecto que preserva el comportamiento es el bloque ausente. Propuesta: "Un config sin el bloque `safety` conserva el comportamiento actual; una instalación nueva trae los valores de la sección Bloque de configuración."
2. **L13 y L86 prometen más de lo que el diseño entrega.** L13: "un job desatendido no fusiona sin una compuerta que haya demostrado poder fallar, no gasta más que un tope conocido, no escribe fuera de su alcance". L86: "ninguno escribe fuera de su worktree". L65 y L202 dicen que los otros harnesses no tienen guard; L72 y L162 dicen que el tope solo se evalúa entre spawns y una oleada puede pasarse. Acotar a "con harness claude/dual y `run.py`" y declarar el margen de sobrepaso.
3. **L50 (G5):** "Ante cualquier error interno bloquea con código 2". L197 lo limita a agentes de la fábrica. Llevar el mismo calificativo a G5.
4. **L372:** "debe resolver en menos de 100 ms por llamada". Meta sin medición ni línea base; marcarla como objetivo a verificar en el banco o quitarla.
5. **L257, L323, L341:** el rechazo cita una secuencia, una aprobación ("al aprobar el plan") o un documento ("la definición del brief") que el lector no puede ver. Dar la razón real o un enlace.

### Nit

6. L158: "Tu sesión normal no tiene esas variables y no se ve afectada." (también L197, "tu sesión normal"). Tutea mientras el documento es impersonal.
7. L23 "nunca coinciden" y L42 "casi siempre se rechaza": inconsistentes y sin evidencia; indicar la condición.
8. L38, L32, L17: el bug de `done` y el bypass `# factory/bin/job` se afirman como hechos, pero solo L223 aclara que salen de leer el código; marcarlos como no reproducidos donde se afirman por primera vez (L239 los trata como casos por correr).
9. L179/L181 y L175/L184 repiten contenido sobre `gate.json` y el conteo `unknown`; fusionar o recortar.
10. L177 vs L183-184: "ninguno es `unknown`" como parte de la condición vs. "el job no se estaciona" como límite. Decir una vez que `unknown` se trata como no vacío.
11. L220: "El umbral por defecto (60) supera el `gate_timeout_sec` de 1800 s." Unidades distintas (minutos vs segundos); además `kind`, `parked_kind` y `NeedsHuman(kind=...)` nombran el mismo concepto; elegir uno.
12. L267-268 (Alt. C): "la única opción que mide si la compuerta puede fallar de verdad" es superlativo, y el contra "depende de un cambio roto genérico que un repo sin lint ni typecheck sobre ese archivo no detecta" es difícil de leer; dividirlo.
13. L78: "Alcance de un solo documento" es un compromiso, no una pregunta; convertirlo en nota o darle responsable y decisión.
14. L257-359: "Rejected by author:" aparece 18 veces, en inglés dentro de un documento en español; el prefijo no aporta información.
15. L5: fecha "2026-11-30".
16. L139 (conservar) conviene moverlo junto a los valores de L133.
17. L116, L118: citas de línea que derivan; fijar a un commit o citar solo funciones.

**Clasificación de cautelas.** CONSERVAR: L139, L223, L183-185, L203. CALIBRAR: L13, L50, L56, L86, L372. REUBICAR: L162 y el sobrepaso de L72 deberían repetirse en la sección 2 (L166).

---

## Resumen de severidades consolidadas

- Blocker: 2 (design B1, B2).
- Major: 10 (design) + 6 (structural) + 5 (style), con solapes: B1/estructural 3/style 5 (alternativas sin razón), L56 (design M10/structural 6/style 1) y garantías sobrestimadas (design M2/style 2).
- Nit: varios; la fecha de L5 la marcan los tres.
