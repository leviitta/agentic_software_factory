# Goldfish Annotated Review Report

Status: resolved (auto accept: 32 PROPOSE FIX aplicados, 2 DECLINE omitidos, 0 CONTEST, 0 ESCALATE)

**Target:** `docs/designs/factory-trustworthy.md` (líneas 1..650, `FeatureRange` de la ronda 3)

Fuente de los hallazgos: `critic_report.md` (etapa 7, ronda 3). Los hallazgos duplicados entre revisores se resuelven una vez, en el ítem principal. Las líneas citadas son las de la versión actual del documento.

**Resumen de la clasificación:** los 41 hallazgos (con duplicados) se agrupan en 34 ítems: 32 `PROPOSE FIX`, 0 `CONTEST`, 0 `ESCALATE` y 2 `DECLINE`.

No se contesta ningún hallazgo: cada uno señala algo que el documento dice o no dice, y un lector que llega sin contexto lo vería igual. Dos propuestas del informe (sacar la gate fuera de `factory_lock`, y exigir `--max-budget-usd` como precondición de `autonomous`) no se aplican como mecanismo nuevo: se resuelven declarando la limitación, porque ya figuran en Future Improvements o dependen del PR 0.

## Prioritized Findings & AI Suggestions

### [Issue 1] [`egm-design-1-1`] - Severity: Blocker
*   **Affected Scope:** Sección 6, pasos 1-5 de `do_merge` local (L369-373).
*   **Discrepancy Description:** `base_sha` se lee en el paso 2, después de integrar la base en el paso 1. Si la base avanza entre ambos pasos, `<after>` no contiene el nuevo `base_sha` y `update-ref` solo compara el valor antiguo: reescribe la base hacia atrás y pierde los commits de otro job.
*   **Rationale:** `git update-ref <ref> <new> <old>` falla solo si `<ref>` no vale `<old>`. Con `<old>` leído después de la integración, el chequeo no detecta el avance. El razonamiento es correcto.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Es un error real del diseño, no una cuestión de redacción.
*   ***Proposed Edit:***
    *   Location: sección 6, lista numerada de `do_merge`.
    *   Change: reordenar los pasos: (1) leer `base_sha`; (2) integrar la base en la rama del job y re-correr los checks si cambió; (3) comprobar `git merge-base --is-ancestor <base_sha> <after>`; si falla, volver al paso 1 sin llamar a `update-ref`; (4) si la base no está activa, `git update-ref refs/heads/<base> <after> <base_sha>`; (5) si está activa y limpia, `git merge --ff-only`. Agregar a las pruebas del PR 7 un caso con dos jobs concurrentes cuya base avanza entre la lectura y la integración.

### [Issue 2] [`egm-design-1-3` = `egm-structural-1-6`] - Severity: Major
*   **Affected Scope:** Bloque de configuración (L225-227) y sección 5, "Se activa con el bloque `safety`" (L325).
*   **Discrepancy Description:** `budget` ausente significa "sin tope" (L225) o 5/25/100 (L227); y el guard nuevo se activa con `safety` o con `safety.guard` según la sección.
*   **Rationale:** Dos reglas distintas sobre controles de seguridad, con resultado ambiguo en el caso que más importa.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Una sola regla elimina la ambigüedad.
*   ***Proposed Edit:***
    *   Location: viñetas "Sin tope", "Sin bloque `safety`" y "Bloque parcial" del bloque de configuración; primer párrafo de "Se activa con el bloque `safety`" en la sección 5.
    *   Change: reemplazar por: "Si el bloque `safety` existe, toda clave ausente toma el valor de `DEFAULTS` (los de la tabla de arriba). Solo un `null` explícito significa sin tope. Si el bloque no existe, la fábrica conserva el comportamiento actual (sin topes, sin timeout, sin detección de gate vacía y con el guard actual). El guard nuevo se activa si y solo si el bloque `safety` existe."

### [Issue 3] [`egm-design-1-2`] - Severity: Major
*   **Affected Scope:** Overview, garantía 2 (L16); sección 1, límites (L255).
*   **Discrepancy Description:** "una oleada paralela puede pasarse (tanto como la suma de las estimaciones de esa oleada)" no vale para claude: su costo es medido, no estimado, y el sobrepaso real es la suma de los spawns en vuelo (hasta `spawn_timeout_sec` cada uno), porque `costs.jsonl` se escribe al terminar.
*   **Rationale:** El texto cuantifica el sobrepaso con una cifra que no corresponde al caso principal.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Hay que declarar la cota correcta. Hacer del corte intra-spawn una precondición de `autonomous` depende de lo que muestre el PR 0 y se deja como decisión posterior.
*   ***Proposed Edit:***
    *   Location: garantía 2 del Overview y viñeta "Límites que se documentan" de la sección 1.
    *   Change: "el tope se evalúa entre spawns; el sobrepaso posible es el costo de los spawns que ya estén en vuelo, hasta `concurrency` spawns de hasta `spawn_timeout_sec` cada uno; si el PR 0 confirma `--max-budget-usd`, el PR 3 lo agrega a la plantilla del runner de claude para acotar cada spawn." Cambiar la garantía a "un job no gasta más que un tope conocido más el costo de los spawns en vuelo".

### [Issue 4] [`egm-design-1-4`] - Severity: Major
*   **Affected Scope:** Sección 5, "Falla cerrado" (L331).
*   **Discrepancy Description:** "cualquier excepción interna terminan en exit 2" deja fuera un `ImportError` de `safety.py`, un intérprete o wrapper ausente, el timeout de 20 s del hook (no bloqueante en Claude Code) y la falta de memoria; y no define qué hace una config ilegible al decidir el rol.
*   **Rationale:** El fail-closed prometido tiene hoyos justo donde los errores son más probables.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** El wrapper `factory/bin/guard` ya existe y es el punto natural para la regla.
*   ***Proposed Edit:***
    *   Location: párrafo "Falla cerrado, solo para agentes de la fábrica".
    *   Change: "El wrapper `factory/bin/guard` ejecuta `guard.py` y decide solo con `FACTORY_AGENT` (variable de entorno, que no depende de ningún archivo): si `guard.py` termina con un código distinto de 0 o 2, o no arranca (`ImportError`, intérprete ausente), el wrapper sale con 2 cuando `FACTORY_AGENT` está definido y con 0 cuando no lo está. Un timeout del hook no bloquea en Claude Code: es un límite conocido y se documenta. Config ilegible: se trata como agente de la fábrica con rol desconocido y se deniega todo." Agregar casos de import roto y de config ilegible a `guard_cases.json`.

### [Issue 5] [`egm-design-1-5`] - Severity: Major
*   **Affected Scope:** Sección 5, regla 4 de la gramática (L338-339).
*   **Discrepancy Description:** una lista de opciones de git denegadas dentro de una lista de permitidos (el patrón que la alternativa H rechaza) se evade con abreviaturas (`--outp=`) y formas pegadas (`-ofile`); `--no-index` y `-O` no están cubiertos.
*   **Rationale:** Git acepta abreviaturas únicas de opciones largas, así que una lista de nombres exactos no basta.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** La corrección coherente con el resto del diseño es permitir por verbo y denegar el resto.
*   ***Proposed Edit:***
    *   Location: regla 4 de la gramática.
    *   Change: reemplazar la lista de denegadas por una lista de opciones permitidas por verbo: `status`: `-s`, `--short`, `-b`, `--branch`, `--porcelain`; `diff`: `--stat`, `--name-only`, `--name-status`, `--cached`, `--staged`, `--no-color`; `log`: `--oneline`, `--stat`, `--name-only`, `--no-color`, `-n<número>`; `show`: `--stat`, `--name-only`, `--no-color`. Cualquier otro token que empiece por `-` se deniega. Los argumentos que no empiezan por `-` (revisiones y rutas) pasan por la regla de rutas.

### [Issue 6] [`egm-design-1-6`] - Severity: Major
*   **Affected Scope:** Sección 5, tokenizado y regla 4 (L336, L339).
*   **Discrepancy Description:** con `posix=True`, `C:\Windows\x` se tokeniza como `C:Windows` más `x` y no se reconoce como ruta absoluta, de modo que la regla de rutas no se aplica en Windows.
*   **Rationale:** La CI incluye Windows (`windows-latest`) y el guard debe funcionar allí.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Es un hueco verificable de la gramática.
*   ***Proposed Edit:***
    *   Location: regla 1 y regla 4.
    *   Change: "La regla de rutas se evalúa sobre el texto crudo del comando y sobre cada token: se rechaza todo argumento que `os.path.isabs` o la expresión `^[A-Za-z]:[\\/]` reconozcan como ruta absoluta, y todo texto crudo que contenga una barra invertida seguida de un nombre de unidad." Agregar casos de rutas de Windows a `guard_cases.json`.

### [Issue 7] [`egm-design-1-7`] - Severity: Major
*   **Affected Scope:** Sección 7, `factory_lock` (L398); CUJ 2 (L145); sección 1 (L262).
*   **Discrepancy Description:** `raise-budget`, `resume`, `approve` y `regate` fallan con "fábrica ocupada" hasta 30 minutos mientras corre una gate; el orden entre `factory_lock` y `spend.lock` no está definido (riesgo de deadlock).
*   **Rationale:** El CUJ 2 depende de un comando que puede no poder ejecutarse.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Sacar la gate del lock ya está en Future Improvements y exige un lease; aquí se declara la limitación y se fija el orden.
*   ***Proposed Edit:***
    *   Location: viñeta de `factory_lock` en la sección 7, CUJ 2 y viñeta de `spend.lock` en la sección 1.
    *   Change: "Orden de candados: `factory_lock` antes que `spend.lock`; ningún código toma `factory_lock` mientras sostiene `spend.lock`." En el CUJ 2 agregar "Si hay una gate en curso, `raise-budget` puede esperar hasta el timeout de 10 s y fallar con 'fábrica ocupada'; el dueño lo reintenta cuando la gate termine."

### [Issue 8] [`egm-design-1-8`] - Severity: Major
*   **Affected Scope:** Sección 1, límite de `flock` (L255); Riesgos (L448); Open Questions (L629).
*   **Discrepancy Description:** "`flock` no es fiable sobre `/mnt/c` bajo WSL" se afirma sin evidencia, y la mitigación ("el mismo helper") repite el mecanismo dudoso, siendo `/mnt/c` el entorno primario del dueño.
*   **Rationale:** Un riesgo sin medir y sin plan alternativo.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Se resuelve midiendo en el PR 0 y avisando desde `doctor`; el diseño de un respaldo se decide con el dato.
*   ***Proposed Edit:***
    *   Location: las tres menciones.
    *   Change: "El PR 0 incluye una prueba de candado sobre el sistema de archivos del repo (dos procesos, `flock` o `msvcrt`). `doctor` repite la prueba y avisa con un WARN si no se excluyen. Si la prueba falla, el PR 2 reemplaza `file_lock` por un archivo creado con `O_CREAT|O_EXCL` con pid y hora." Mover la pregunta al orden de las Open Questions (PR 0 → PR 2).

### [Issue 9] [`egm-design-1-9`] - Severity: Major
*   **Affected Scope:** Sección 4, detección de auth y payments (L311-312); Riesgos (L451).
*   **Discrepancy Description:** la única barrera humana en `autonomous` es una heurística por nombre de directorio, `doctor` no verifica cobertura, y el riesgo figura como "Mitigado".
*   **Rationale:** El estado "Mitigado" afirma un efecto que el diseño no mide.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Se acepta la parte de documentar y mostrar la cobertura; el registro de confirmación (`surfaces_confirmed`) agrega un campo y queda como decisión del dueño.
*   ***Proposed Edit:***
    *   Location: sección 4, viñeta de detección; fila de Riesgos.
    *   Change: "`doctor` lista, para `auth` y `payments`, las rutas que cubren y cuántos archivos rastreados coinciden, para que el dueño vea la cobertura antes de habilitar `autonomous`." Cambiar el estado del riesgo a "Mitigación parcial".

### [Issue 10] [`egm-design-1-10` = `egm-structural-1-1`] - Severity: Major
*   **Affected Scope:** Alternative R (L559-563); Overview (L22); nota de apertura de Alternatives (L453).
*   **Discrepancy Description:** el rechazo de dividir el documento se funda en "decisión del dueño"; `concepts_brief.md` no se enlaza; y no se justifica por qué G7 y G9 quedan fuera de los cuatro problemas.
*   **Rationale:** El estándar pide un trade-off técnico o un enlace, no una autoridad sin referencia.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Hay razón técnica (claves y comandos compartidos) y el enlace falta.
*   ***Proposed Edit:***
    *   Location: Alternative R y párrafo "Alcance y autoridad".
    *   Change: abrir el rechazo con la razón técnica ("las piezas comparten `policy.autonomy`, el bloque `safety`, `parked_kind`, `parked_from` y los comandos nuevos; dividir obliga a repetirlos o referenciarlos y `init` es requisito de `supervised`") y añadir el enlace `[concepts_brief.md](../../concepts_brief.md)` en la sección "Decisiones del dueño". Para G7 y G9, escribir una frase que diga que no responden a un problema de "The Problem" y que se incluyen por el brief.

### [Issue 11] [`egm-structural-1-2`] (+ `egm-design-1-13`) - Severity: Major
*   **Affected Scope:** Alternatives Considered (L453-617).
*   **Discrepancy Description:** faltan alternativas para G9 (conservar `--no-ff`), G8 (`init`), G6 (diagnóstico) y el mecanismo de timeout; "salvo indicación contraria" no se usa.
*   **Rationale:** Decisiones de diseño sin alternativa registrada.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Cada una tiene un trade-off real y se puede escribir sin inventar.
*   ***Proposed Edit:***
    *   Location: al final de Alternatives, antes de Non-Functional Requirements; y la frase de apertura.
    *   Change: agregar cuatro alternativas. **`--no-ff` en el checkout principal** (rechazada: exige el checkout limpio y en la base y modifica el directorio de trabajo del dueño). **`init` solo con detección de stack** (rechazada: deja `surfaces` con la plantilla `src/...` y la regla de aprobación humana no dispara). **Diagnóstico solo con logs** (rechazada: no responde "de qué espera este job"). **`subprocess.run(timeout=)`** (rechazada: mata solo el proceso hijo y no a sus descendientes, y los agentes lanzan procesos). Quitar "salvo indicación contraria".

### [Issue 12] [`egm-structural-1-3`] - Severity: Major
*   **Affected Scope:** Alternativas C, F, N, T y U.
*   **Discrepancy Description:** el campo "Reason for Rejection" describe adopciones parciales o aplazamientos, no rechazos; T depende de una pregunta abierta.
*   **Rationale:** Mezcla rechazo con uso complementario.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Basta reescribir cada razón para empezar por el rechazo.
*   ***Proposed Edit:***
    *   Location: razón de C, F, N, T y U.
    *   Change: empezar cada una con "Rechazada como mecanismo único/ solución completa porque ...", y pasar el uso complementario a una segunda frase "Se usa además como ...". En N, reemplazar "queda fuera de esta versión" por la razón técnica (se desactualiza cuando cambian los prompts).

### [Issue 13] [`egm-structural-1-4`] - Severity: Major
*   **Affected Scope:** Open Questions (L97-104).
*   **Discrepancy Description:** el encabezado dice "Ordenadas por el PR que bloquean" y el orden real es PR 0→1, 0→2, 0→3, 0→1, antes del 4, al empezar el 2, 7, 9.
*   **Rationale:** El orden declarado no se cumple.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Corrección mecánica.
*   ***Proposed Edit:***
    *   Location: lista de Open Questions.
    *   Change: reordenar por el PR en que se necesita la respuesta: PR 0 (cuatro preguntas), antes del PR 2 (`drive()`), antes del PR 4 (runners fuera de la tabla), PR 7 (`update-ref`), PR 9 (hooks de otros harnesses); y el encabezado pasa a "Ordenadas por el PR en que se necesita la respuesta".

### [Issue 14] [`egm-structural-1-5` + `egm-style-1-7`] - Severity: Major
*   **Affected Scope:** Overview, "Alcance y autoridad" (L22-36).
*   **Discrepancy Description:** "sus PRs (7 a 9)" incluye el PR 8 (`init`), que el propio documento llama requisito de seguridad de `supervised`; y G8 tampoco responde a los cuatro problemas pero solo se justifica aparte.
*   **Rationale:** Un rango incorrecto y una justificación incompleta.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** G8 sí responde parte del problema 1 (la regla de aprobación humana no dispara en otro layout).
*   ***Proposed Edit:***
    *   Location: párrafo "Alcance y autoridad".
    *   Change: "G7 (banco) y G9 (modo local) no responden a ninguno de los cuatro problemas; sus PRs (7 y 9) quedan condicionados a los datos del PR 0. G8 (`init` universal, PR 8) responde la parte del problema 1 sobre superficies que no coinciden con el repo." Agregar "condicionados a los datos del PR 0" = "se revisa su diseño con las respuestas del PR 0 antes de implementarlos".

### [Issue 15] [`egm-style-1-1`] - Severity: Major
*   **Affected Scope:** Encabezado, `Status` (L4).
*   **Discrepancy Description:** "Draft (revisado dos veces con `egm-review`)" afirma un historial no verificable que envejece.
*   **Rationale:** Mezcla estado con historial.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Corrección directa.
*   ***Proposed Edit:***
    *   Location: línea de `Status`.
    *   Change: `*   **Status:** Draft`.

### [Issue 16] [`egm-style-1-2`] - Severity: Major
*   **Affected Scope:** The Problem (L40).
*   **Discrepancy Description:** "el PR 0 y las pruebas de caracterización del plan los confirman" está en presente sobre verificación futura; "Nunca se ha corrido con agentes reales" es universal.
*   **Rationale:** Afirmaciones sin evidencia en el texto.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** La fuente de la afirmación es el dueño, y se puede decir así.
*   ***Proposed Edit:***
    *   Location: segundo párrafo de The Problem.
    *   Change: "Según el dueño, la fábrica no se ha probado con agentes reales: las 21 pruebas usan agentes y un `gh` falsos. Los hallazgos de abajo salen de leer el código, no de ejecutarlo; el PR 0 y las pruebas de caracterización del plan los confirmarán o los refutarán."

### [Issue 17] [`egm-style-1-3` + `egm-design-1-11`] - Severity: Major
*   **Affected Scope:** Overview (L13, L17); CUJ 1 (L139); sección 5 (L323, L354).
*   **Discrepancy Description:** "garantía" y "ningún agente de la fábrica escribe fuera de su worktree" contradicen el modelo de amenaza ("no es un sandbox": `checks.sh --fast` ejecuta código arbitrario).
*   **Rationale:** Se sobreafirma frente al propio modelo.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Basta acotar el vocabulario y el alcance.
*   ***Proposed Edit:***
    *   Location: introducción de las cuatro garantías, punto 3 y CUJ 1.
    *   Change: "garantía" → "objetivo de diseño"; punto 3 → "el guard deniega las escrituras directas de un agente de la fábrica fuera de su alcance (Write, Edit y los comandos de Bash permitidos); no contiene el código que ejecutan los comandos permitidos"; CUJ 1: "ningún agente de la fábrica escribe fuera de su worktree mediante una herramienta Write, Edit o un comando Bash directo".

### [Issue 18] [`egm-style-1-4` + `egm-structural-1-8`] - Severity: Major
*   **Affected Scope:** Overview, punto 3 (L17).
*   **Discrepancy Description:** la salvedad "Esta garantía depende de que el PR 0 confirme ..." vive dentro de la lista y deja un `;` colgante antes del punto 4.
*   **Rationale:** La salvedad ya está en Open Questions.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Se mueve y se remite.
*   ***Proposed Edit:***
    *   Location: punto 3 del Overview.
    *   Change: quitar la frase en negrita y terminar el punto con "(depende de la primera pregunta abierta, que resuelve el PR 0)".

### [Issue 19] [`egm-style-1-5`] - Severity: Major
*   **Affected Scope:** Bloque de configuración (L224) y Riesgos (L440).
*   **Discrepancy Description:** los valores iniciales aparecen "sin medición" en dos lugares sin criterio de qué los reemplaza.
*   **Rationale:** Duplicación sin responsable.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Un solo lugar y un criterio.
*   ***Proposed Edit:***
    *   Location: viñeta "Valores iniciales" del bloque de configuración; fila de Riesgos de la estimación.
    *   Change: dejar una sola nota: "Los valores iniciales no salen de una medición. El PR 0 mide el costo de una llamada mínima; el dueño fija `unmeasured_usd_per_spawn` con el costo medido de un spawn típico de claude, y ajusta los topes". La fila de Riesgos remite a esa nota.

### [Issue 20] [`egm-style-1-6`] - Severity: Major
*   **Affected Scope:** Non-Goals (L80, L84, L87-88); Riesgos (L425).
*   **Discrepancy Description:** "las seis integraciones" (egm, graphify, headroom, ponytail, caveman, karpathy) no están en el Glosario.
*   **Rationale:** Un lector sin contexto no sabe qué son.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Basta una entrada de Glosario.
*   ***Proposed Edit:***
    *   Location: Glosario.
    *   Change: "**Integraciones:** complementos opcionales de los agentes, listados en `config.integrations` (egm, graphify, headroom, ponytail, caveman, karpathy). Cada una se enciende o apaga con su clave `enabled`."

### [Issue 21] [`egm-style-1-8`] - Severity: Major
*   **Affected Scope:** Sección 1 (L248); sección 5 (L192, L327).
*   **Discrepancy Description:** "se supone que heredan el entorno; el PR 0 lo confirma" mezcla supuesto y hecho; L327 usa como definitivo el campo que L192 llama pregunta abierta.
*   **Rationale:** Un supuesto presentado como hecho.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Cambio de redacción.
*   ***Proposed Edit:***
    *   Location: las tres menciones.
    *   Change: "Se asume (sin verificar) que los hooks heredan el entorno del proceso padre; el PR 0 lo comprueba." En la sección 5: "si `agent_type` llega, se usa; si no, se usa `FACTORY_AGENT`".

### [Issue 22] [`egm-style-1-9` + `egm-structural-1-9`] - Severity: Major
*   **Affected Scope:** Sección 5, modelo de amenaza (L323); bloque de configuración (L229).
*   **Discrepancy Description:** "el comando `scrub_env`" no es un comando: es una clave de configuración; el "caso concreto" que reduce no se nombra.
*   **Rationale:** Término impreciso.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Corrección de redacción.
*   ***Proposed Edit:***
    *   Location: último párrafo del modelo de amenaza.
    *   Change: "La clave `safety.scrub_env` reduce un caso concreto: que un test o un hook de git del repo haga `git push` autenticado con las credenciales del agente."

### [Issue 23] [`egm-style-1-10` + `egm-design-1-14`] - Severity: Major
*   **Affected Scope:** Sección 9, capa 0 (L422); Non-Functional Requirements (L630).
*   **Discrepancy Description:** la meta de 100 ms por llamada no tiene base ni acción si se supera, y en `/mnt/c` bajo WSL el arranque de Python y `git rev-parse` suelen superarla.
*   **Rationale:** Un objetivo sin criterio de aceptación.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Se define el criterio o se elimina.
*   ***Proposed Edit:***
    *   Location: ambas menciones.
    *   Change: "Objetivo no medido todavía: que el guard resuelva en menos de 100 ms (p95) en el entorno del dueño. La capa 0 registra el valor medido; si se supera, se documenta y se ajusta el objetivo o se evita el `git rev-parse` por llamada."

### [Issue 24] [`egm-design-1-12`] - Severity: Nit
*   **Affected Scope:** Sección 5 (L333, L73).
*   **Discrepancy Description:** el matcher incluye `MultiEdit` y `NotebookEdit`, que no se tratan; `Read`, `Glob` y `Grep` no se mencionan.
*   ***AI Suggestion:*** PROPOSE FIX (la corrección es de una línea y evita una duda real)
*   ***Justification:*** Es una duda legítima de un implementador.
*   ***Proposed Edit:***
    *   Location: párrafo "Write/Edit".
    *   Change: agregar "`MultiEdit` y `NotebookEdit` se tratan como Write/Edit. `Read`, `Glob` y `Grep` no se restringen por ruta."

### [Issue 25] [`egm-structural-1-7`] - Severity: Nit
*   **Affected Scope:** Encabezados y columna "Estado" de Riesgos (L434, L106, L427, L453).
*   **Discrepancy Description:** encabezados mezclados inglés/español y valores libres en "Estado".
*   ***AI Suggestion:*** PROPOSE FIX (solo el vocabulario de "Estado"); DECLINE (idioma de encabezados)
*   ***Justification:*** Los encabezados en inglés vienen de la plantilla de diseño del skill. El vocabulario de "Estado" sí se puede cerrar.
*   ***Proposed Edit:***
    *   Location: columna "Estado" de Riesgos.
    *   Change: vocabulario cerrado: "Aceptado", "Mitigación prevista", "Mitigación parcial", "Abierto hasta el PR N".

### [Issue 26] [`egm-structural-1-9`] - Severity: Nit
*   **Affected Scope:** `Status`, `gate_timeout_sec` (L224), "Plan Detallado" (L635), `--max-usd`, Glosario.
*   **Discrepancy Description:** `gate_timeout_sec` vive en `commands` (`config.json`), no en `safety`; el documento alterna "Plan Detallado" y "Detailed Implementation Plan"; `--max-usd` aparece solo en dos sitios.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Correcciones de exactitud menores.
*   ***Proposed Edit:***
    *   Location: la regla de `run_max_idle_sec` y las menciones de "Plan Detallado".
    *   Change: "`commands.gate_timeout_sec` (clave existente, 1800 s por defecto)"; usar "Detailed Implementation Plan" en todas partes; el Glosario se mantiene al principio.

### [Issue 27] [`egm-style-1-11`] - Severity: Nit
*   **Affected Scope:** Sección 4 (L318-319); Riesgos (L445).
*   **Discrepancy Description:** "riesgo aceptado" con una mitigación que no responde; no dice qué decide el operador cuando una aprobación no tiene `diff_id`.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Una frase aclara.
*   ***Proposed Edit:***
    *   Location: sección 4, último punto.
    *   Change: "Un `human_approval` sin `diff_id` se acepta; `doctor` lo avisa y el dueño decide si lo re-aprueba."

### [Issue 28] [`egm-style-1-12`] - Severity: Nit
*   **Affected Scope:** G2 y G9 (L69, L74, L77).
*   **Discrepancy Description:** "plan de pruebas" no se define ni se enlaza.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** También lo señaló la prueba de comprensión.
*   ***Proposed Edit:***
    *   Location: criterios de G2 y G9.
    *   Change: "los casos de autonomía y aprobación del ítem 9 (PR 5) de Target Files" y "los casos de modo local del ítem 9 (PR 7)".

### [Issue 29] [`egm-style-1-13`] - Severity: Nit
*   **Affected Scope:** Overview y todo el documento (L11, L20, L23).
*   **Discrepancy Description:** "dueño" no se define y alterna con "persona técnica" y "quien edite".
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Una entrada de Glosario.
*   ***Proposed Edit:***
    *   Location: Glosario.
    *   Change: "**Dueño:** la persona que instala la fábrica en un repo y edita su `config.json`; es quien aprueba, rechaza y sube topes."

### [Issue 30] [`egm-style-1-14`] - Severity: Nit
*   **Affected Scope:** Sección 5 (L323, L226, L239).
*   **Discrepancy Description:** "puede hacer cualquier cosa" es hipérbole; el documento alterna "lista de permitidos", `bash_allow` y "allowlist".
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Unificar el término y cambiar la frase.
*   ***Proposed Edit:***
    *   Location: modelo de amenaza y menciones.
    *   Change: "puede ejecutar cualquier código del repo" y el término "lista de permitidos (`bash_allow`)" en todo el documento.

### [Issue 31] [`egm-style-1-15`] - Severity: Nit
*   **Affected Scope:** Secciones 1 y 3 (L255, L295).
*   **Discrepancy Description:** "Límites que se documentan" no dice dónde.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** El destino es el README (ya figura en el Plan Detallado).
*   ***Proposed Edit:***
    *   Location: ambas viñetas.
    *   Change: "Límites que se documentan en el README:".

### [Issue 32] [`egm-style-1-16` + `egm-style-1-17`] - Severity: Nit
*   **Affected Scope:** Sección 7 (L398), Riesgos (L441, L451).
*   **Discrepancy Description:** relleno redundante con Future Improvements; "Mitigado" afirma un efecto no medido; el riesgo del comando fuera de lista aparece duplicado.
*   ***AI Suggestion:*** DECLINE (duplicación entre riesgo y sección) / PROPOSE FIX (palabra "Mitigado")
*   ***Justification:*** La tabla de riesgos resume a propósito lo que las secciones detallan. El cambio de "Mitigado" ya lo cubre el vocabulario cerrado del ítem 25.
*   ***Proposed Edit:***
    *   Location: columna "Estado".
    *   Change: sustituido por el vocabulario cerrado del ítem 25.

### [Issue 33] [`egm-style-1-18`] - Severity: Nit
*   **Affected Scope:** Hechos del código (L194).
*   **Discrepancy Description:** "La referencia estable en este documento es el nombre de la función..." es un metacomentario editorial.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** El documento ya cita funciones por nombre.
*   ***Proposed Edit:***
    *   Location: última viñeta de "Hechos del código".
    *   Change: eliminar la viñeta.

### [Issue 34] [`egm-structural-1-8` (parte de encabezados)] - Severity: Nit
*   **Affected Scope:** Secciones 3 y 5 (L271-307, L321-362).
*   **Discrepancy Description:** pseudo-encabezados en negrita ("**Modelo de amenaza.**", "**Canario.**") en lugar de H4.
*   ***AI Suggestion:*** DECLINE
*   ***Justification:*** Es una preferencia de estilo; las secciones usan negrita para subdivisiones cortas y no afecta la lectura.
*   ***Proposed Edit:***
    *   Location: n/a
    *   Change: sin cambio.

## Estado de la clasificación

| Categoría | Cantidad |
| --- | --- |
| PROPOSE FIX | 32 ítems (el ítem 25 declina además la parte del idioma de los encabezados, que viene de la plantilla del skill) |
| CONTEST | 0 |
| ESCALATE | 0 |
| DECLINE | 2 (ítem 32: duplicación del riesgo del comando fuera de lista; ítem 34: pseudo-encabezados en negrita) |
