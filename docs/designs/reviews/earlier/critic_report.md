# Goldfish Review Report (Ronda 1, Stage 7 Critic Review)

**Target:** `/mnt/c/Users/avdia/OneDrive/Desktop/Proyectos/Personales/AgenticSoftwareFactory/.claude/worktrees/concepts-brief/docs/designs/factory-trustworthy.md` (líneas 1..650)

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-design` | completed |
| `egm-structural` | completed |
| `egm-style` | completed |

Failed Reviewers: ninguno.

Totales: 1 Blocker, 19 Major, 21 Nit (sin deduplicar entre revisores; los cruces se indican).

## Blockers

### egm-design-1-1 - Blocker - L369-373 (sección 6, `do_merge` local)
> "2. Leer `base_sha` de la rama base." ... "4. Si no está activa: `git update-ref refs/heads/<base> <after> <base_sha>`, que solo se aplica si la base sigue en `base_sha`."

`base_sha` se lee en el paso 2, después de integrar la base en el paso 1. Si la base avanza entre ambos pasos, `<after>` no contiene el nuevo `base_sha`, pero `update-ref` solo compara el valor antiguo y se aplica. Reescribe la base hacia atrás y pierde los commits de otro job. El paso 5 solo detecta el fallo de `update-ref`. Recomendación: leer `base_sha` antes del paso 1, o exigir `git merge-base --is-ancestor <base_sha> <after>` justo antes de `update-ref`; añadir prueba con dos jobs concurrentes.

## Major

### egm-design-1-2 - L16, L255 (cota de gasto)
> "un job no gasta más que un tope conocido" / "una oleada paralela puede pasarse (tanto como la suma de las estimaciones de esa oleada)"

Para claude el costo es medido, no estimado; el sobrepaso real es la suma de spawns en vuelo (hasta 1800 s cada uno), y `costs.jsonl` se escribe al terminar. El único corte intra-spawn (`--max-budget-usd`) sigue abierto. Corregir la garantía 2 o exigir ese corte en PR 3 para `autonomous`.

### egm-design-1-3 - L225, L227, L325 (defaults de `safety`) [cruza con egm-structural-1-6]
> "Un valor `null` en un tope, o la clave `budget` ausente, significan lo mismo: sin tope." / "Una clave ausente dentro de `safety` toma los valores de la tabla de defaults" / "Con `safety.guard` presente, el guard aplica todo lo de esta sección"

Contradicción fail-open en controles de seguridad: `budget` ausente es "sin tope" (L225) o 5/25/100 (L227); la activación del guard depende de `safety` o de `safety.guard` (L325 vs L226-227). Regla única propuesta: `safety` presente implica DEFAULTS completos; sin tope solo con `null` explícito.

### egm-design-1-4 - L73, L331 (fail-closed del guard)
> "Falla cerrado, solo para agentes de la fábrica. JSON de entrada inválido, config ilegible o cualquier excepción interna terminan en exit 2."

Quedan fuera: `ImportError` de `safety.py`, intérprete/wrapper ausente, timeout de hook de 20 s (no bloqueante), OOM. Además no se define qué pasa con config ilegible al decidir el rol. Especificar un wrapper que capture todo y decida con solo `FACTORY_AGENT`/`agent_type`; añadir casos de import roto y timeout.

### egm-design-1-5 - L338-339 (opciones de git denegadas)
> "se deniegan además estas opciones en cualquier posición: `-c`, `-C`, `--git-dir`, `--work-tree`, `--exec-path`, `--output`, `-o`, `--ext-diff` y `--textconv`."

Lista de denegados dentro de una lista de permitidos (el patrón que rechaza la alternativa H). Git acepta abreviaturas (`--outp=`) y formas pegadas (`-ofile`); `--no-index` y `-O` no cubiertos. Usar flags permitidos por verbo; denegar todo `-` desconocido.

### egm-design-1-6 - L336, L339 (tokenizado y Windows)
> "El guard usa `shlex.shlex(comando, posix=True, punctuation_chars=True)`"

Con `posix=True`, `C:\Windows\x` se tokeniza como `C:Windows x`, no se detecta como ruta absoluta y la regla 4 no aplica. Usar `os.path.isabs`/regex de unidad sobre texto crudo y token; casos en `guard_cases.json`.

### egm-design-1-7 - L398, L145, L262 (`factory_lock` vs intervención humana)
> "`factory_lock` hoy se mantiene durante todo `tick-all`, incluidos gates de hasta 1800 s"

CUJ 2, `raise-budget`, `resume`, `approve` y `regate` fallan con "fábrica ocupada" hasta 30 min. Orden `factory_lock` -> `spend.lock` sin definir (riesgo de deadlock). Fijar orden de locks y sacar la gate del lock o declarar la limitación en el CUJ 2.

### egm-design-1-8 - L255, L448, L629 (`flock` en `/mnt/c`)
> "`flock` no es fiable sobre `/mnt/c` bajo WSL"

Sin evidencia, y la mitigación ("el mismo helper") repite el mecanismo dudoso; el repo vive en `/mnt/c/.../OneDrive`, entorno primario. Mover la prueba al PR 0 y definir fallback (`O_EXCL` + pid) o aviso de `doctor`.

### egm-design-1-9 - L311-312, L451 (auth/payments en `autonomous`)
> "Un directorio como `src/users/session.py` o `lib/security/` no se detecta como auth; el dueño lo confirma editando `surfaces`"

La única barrera humana en `autonomous` es una heurística por nombre; `doctor` no verifica cobertura. Exigir confirmación registrada (`surfaces_confirmed`) y bajar el estado del riesgo a "Parcial".

### egm-design-1-10 - L22, L455, L563 (rechazo por decisión del dueño) [cruza con egm-structural-1-1]
> "Todas las alternativas fueron descartadas por el autor del documento, salvo indicación contraria." / "un solo documento con las nueve piezas, por decisión del dueño."

El estándar prohíbe fundar el rechazo en un mantenedor sin enlace. Enlazar la sección de `concepts_brief.md` o dar un trade-off técnico; justificar G7/G9 fuera de los cuatro problemas.

### egm-structural-1-1 - L559-563, L22 (Alternative R)
Mismo hallazgo que egm-design-1-10 (rechazo basado solo en "decisión del dueño"; `concepts_brief.md` sin enlace).

### egm-structural-1-2 - L453-617 (cobertura de Alternatives)
> "Todas las alternativas fueron descartadas por el autor del documento, salvo indicación contraria."

Faltan alternativas para G9 (modo local, p. ej. conservar `--no-ff`), G8 (`init`), G6 (diagnóstico) y el mecanismo de timeout. "salvo indicación contraria" no tiene uso.

### egm-structural-1-3 - L463-617 (Alternativas C, F, N, T, U)
> "se adopta como complemento de `fstep`" / "queda fuera de esta versión" / "se usa como complemento si el PR 0 confirma que existe"

`Reason for Rejection` describe adopciones parciales o aplazamientos, no rechazos; T depende de una pregunta abierta. Separar rechazo de uso complementario.

### egm-structural-1-4 - L97-104 (orden de Open Questions)
> "Ordenadas por el PR que bloquean."

Orden real: PR 0->1, 0->2, 0->3, 0->1, antes del 4, al empezar el 2, 7, 9. No cumple lo declarado.

### egm-structural-1-5 - L22 vs L26-36, L560-563 (PRs condicionados)
> "se entregan por esa decisión y sus PRs (7 a 9) quedan condicionados a los datos del PR 0."

G9=PR 7, G8=PR 8, G7=PR 9; "7 a 9" incluye `init` (PR 8), que L562 llama "requisito de seguridad de `supervised`". Corregir a "PR 7 y PR 9" o explicar. [cruza con egm-style-1-7]

### egm-structural-1-6 - L226-227 vs L325 (activación del guard)
Mismo hallazgo que egm-design-1-3 (criterio de activación ambiguo entre secciones).

### egm-style-1-1 - L4
> "Status: Draft (revisado dos veces con `egm-review`)"

Afirma un historial no verificable que envejece; reemplazar por el estado real o quitar el paréntesis. [cruza con egm-structural-1-9]

### egm-style-1-2 - L40
> "Los hallazgos de abajo salen de leer el código, no de ejecutarlo; el PR 0 y las pruebas de caracterización del plan los confirman."

Presente sobre verificación futura: "los confirmarán o refutarán". "Nunca se ha corrido con agentes reales" es universal sin evidencia.

### egm-style-1-3 - L13, L17, L139 (garantía vs modelo de amenaza) [cruza con egm-design-1-11]
> "un agente de la fábrica no escribe fuera de su alcance mediante las herramientas Write, Edit y Bash"

"Garantía" contradice L323 ("no es un sandbox"; `bash factory/checks.sh --fast` ejecuta código arbitrario). Usar "objetivo de diseño" y acotar a escrituras directas.

### egm-style-1-4 - L17 (caveat dentro de la lista de garantías)
> "**Esta garantía depende de que el PR 0 confirme que el guard puede identificar a los agentes de la fábrica;**"

Debe vivir en Open Questions (ya en L97); `;` colgante antes del ítem 4. [cruza con egm-structural-1-8]

### egm-style-1-5 - L224, L440 (valores iniciales sin criterio)
> "Los números no salen de una medición; el dueño los ajusta" / "Valor configurable; se recalibra con los datos del PR 0"

Consolidar en un lugar: qué dato del PR 0 los reemplaza y quién decide.

### egm-style-1-6 - L80, L84, L87-88, L425 (integraciones sin definir)
> "Fijar versiones de las integraciones (egm, graphify, headroom, ponytail, caveman, karpathy: complementos opcionales de los agentes). El banco arranca con las seis apagadas"

Términos ausentes del Glosario.

### egm-style-1-7 - L22 (piezas extra y mezcla de idiomas)
> "Las piezas G7 (banco) y G9 (modo local) no responden a ninguno de los cuatro problemas de \"The Problem\""

G8 tampoco responde a los cuatro problemas pero solo se justifica aparte (L65); títulos mezclan inglés y español.

### egm-style-1-8 - L248, L192, L327 (supuesto vs hecho)
> "Los hooks de Claude Code se ejecutan como procesos hijos y se supone que heredan el entorno; el PR 0 lo confirma."

Escribir "se asume (sin verificar); el PR 0 lo comprueba". L327 usa como definitivo el campo que L192 llama pregunta abierta.

### egm-style-1-9 - L323 (`scrub_env` no es un comando)
> "el comando `scrub_env` (abajo) reduce un caso concreto."

Es una clave de config (L229, L358); nombrar el caso concreto. [cruza con egm-structural-1-9]

### egm-style-1-10 - L422, L630 (meta de 100 ms) [cruza con egm-design-1-14]
> "La meta de 100 ms por llamada del guard es un objetivo que esta capa mide."

Sin base ni acción si se supera; definir criterio (p95 en WSL) o eliminar.

## Nit

- **egm-design-1-11** (L139, L323, L354): CUJ 1 "ningún agente de la fábrica escribe fuera de su worktree mediante Write, Edit o Bash" sobreafirma frente al modelo de amenaza; matizar a comandos Bash directos.
- **egm-design-1-12** (L333, L73): el matcher incluye `MultiEdit` y `NotebookEdit`, no tratados; declarar que `Read`/`Glob`/`Grep` quedan sin restricción de ruta.
- **egm-design-1-13** (L374, L405): sin alternativa para `--no-ff` -> fast-forward ni para G8; añadir una breve para cada una.
- **egm-design-1-14** (L630, L422): meta de 100 ms sin respaldo en `/mnt/c`; ver egm-style-1-10.
- **egm-structural-1-7** (L434, L106, L427, L453): encabezados mezclan inglés y español; la columna "Estado" de riesgos usa valores libres ("Aceptado", "Mitigado", "Abierto hasta el PR 0"...); cerrar vocabulario.
- **egm-structural-1-8** (L17, L271-307, L321-362): `;` colgante en L17; pseudo-encabezados en negrita ("**Modelo de amenaza.**", "**Canario.**") en lugar de H4.
- **egm-structural-1-9** (L5, L106-131, L194, L224, L323, L380, L425): Status mezcla estado e historial; `scrub_env` no es comando; `gate_timeout_sec` vive en `commands` (config.json L58), no en `safety`; "Plan Detallado" vs "Detailed Implementation Plan" (L635); `--max-usd` solo en L425/L631; Glosario lejos de su primer uso (L11).
- **egm-style-1-11** (L318-319, L445): "riesgo aceptado" con mitigación que no responde; aprobación sin `diff_id` aceptada sin decir qué decide el operador.
- **egm-style-1-12** (L69, L74, L77): "plan de pruebas" sin definir ni enlazar; citar sección exacta.
- **egm-style-1-13** (L11, L20, L23 y varios): "dueño" sin definir en el Glosario, mezclado con "persona técnica" y "quien edite".
- **egm-style-1-14** (L323, L226, L239): "puede hacer cualquier cosa" es hipérbole; alternan "lista de permitidos", `bash_allow` y "allowlist".
- **egm-style-1-15** (L255, L295): "Límites que se documentan:" sin decir dónde.
- **egm-style-1-16** (L398, L441, L451): relleno redundante con Future Improvements; "Mitigado" afirma efecto no medido; usar "Mitigación prevista".
- **egm-style-1-17** (L360, L441): riesgo del comando legítimo fuera de lista duplicado en la tabla.
- **egm-style-1-18** (L194): "La referencia estable en este documento es el nombre de la función..." es metacomentario editorial.

## Hallazgos duplicados entre revisores

- Activación/defaults de `safety`: egm-design-1-3 = egm-structural-1-6.
- Rechazo "por decisión del dueño": egm-design-1-10 = egm-structural-1-1.
- Garantía vs modelo de amenaza: egm-style-1-3 ~ egm-design-1-11.
- Meta de 100 ms: egm-style-1-10 ~ egm-design-1-14.
- `scrub_env` como "comando": egm-style-1-9 ~ egm-structural-1-9.
