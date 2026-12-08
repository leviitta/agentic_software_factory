# Goldfish Review Report (Etapa 7, Critic Review)

**Target:** `docs/designs/fabrica-uso-real-riesgo-bajo.md` (líneas 1..270, antes de "Detailed Implementation Plan")

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-design` | completed |
| `egm-structural` | completed |
| `egm-style` | completed (no se aportó estándar) |

Resumen: 2 Blocker, 17 Major, 20 Nit. Las referencias `archivo:línea` del código las verificó solo `egm-design`; structural y style no.

---

## Blocker

### design-1-1 Estacionar por `diff_size` no deja camino de resolución coherente - Severity: Blocker
* **Lens:** `egm-design`
* **Scope:** 80, 136-140, 175
* **Descripción:** `cmd_approve` (job.py:1772-1792) acepta cualquier job en `needs-human` con `GATE: PASS` e `integrity_ok` y lo manda a `merging`, sin revisores ni aprobador. El texto dice que la persona "revisa con `review.md` o aprueba con `job approve`", pero `write_review_md` solo se llama tras el PASS de los revisores (job.py:1496-1497), así que con `diff_size` no existe `review.md`. `resume` solo atiende `budget` (job.py:1796) y `job why` no tiene pista para `diff_size` (job.py:1905-1906). No se define el reintento tras `feedback`.
* **Rationale:** El único camino real para el diff grande es aprobar a ciegas, justo en los diffs más riesgosos. Es peor que hoy. Defina quién genera el resumen o `review.md`, cómo se sale del estacionamiento y qué impide aprobar sin leer.

### design-1-2 La regla "riesgo bajo" no se cumple como se afirma - Severity: Blocker
* **Lens:** `egm-design`
* **Scope:** 82-85, 120-128, 182-186
* **Descripción:** (a) `policy.human_approval.risks` es solo `["high"]` (config.json:199-201), así que un job `medium` fuera de `tests/` y `docs/` pasa sin persona. Hay que añadir `medium`. (b) En `autonomous`, `human_required` devuelve solo `by_surface` (job.py:417-418), así que la condición 1 no opera. (c) La condición 3 ("todo archivo bajo *una* superficie") se anula con cualquier superficie comodín (`app/`, `backend` de la plantilla). (d) El CUJ 2 contradice la config de la línea 186: `app/security.py` caería bajo `auth` o `ratelimit` y dejaría de ser "sin clasificar".
* **Rationale:** El invariante central del diseño ("riesgo bajo sin persona, resto con persona") no lo garantiza el mecanismo propuesto. Decida si cuentan solo superficies con piso `medium`/`high` y reconcilie el CUJ 2 con la config.

---

## Major

### design-1-3 Cambio 4 mal descrito y dependencia oculta con el Cambio 1 - Severity: Major
* **Lens:** `egm-design`
* **Scope:** 173, 197-198, 266
* **Descripción:** `job.py:1605` no es "el merge local con `git fetch`": está en la rama `else` de `local` (1601-1605); en local se usa `rev-parse refs/heads/<base>` (1602) y los llamadores reales son `create_worktree` (816) y `refresh_worktree` (838). En local con remoto, `job["base_ref"]` es `origin/<base>`, obsoleto, así que el Cambio 1 calcularía un diff inflado con commits de jobs ya fusionados y dispararía `diff_size` falsos. El fallback real es `job['base']` (job.py:1483), no `base_ref()`.
* **Rationale:** "El Cambio 4 es independiente" es falso en local. Debe ir antes del núcleo o dentro de él. El plan ya lo ordena así; alinee las líneas 173 y 266.

### design-1-4 No se explora la solución inmediata del `cwd=REPO` - Severity: Major
* **Lens:** `egm-design`
* **Scope:** 71, 173
* **Descripción:** Se afirma que inyectar el diff es "la única vía que sirve". `make_spawn` ya acepta `cwd`; bastaría pasar el worktree. No se investiga por qué el aprobador corre en `REPO` (¿aislamiento deliberado, `integrity_ok`, `SPECIAL_ROLES` en guard.py:46?). Ninguna alternativa lo considera.
* **Rationale:** Afirmación de unicidad sin evidencia. Explique el `cwd=REPO` y evalúe la alternativa.

### design-1-5 Diagnóstico de la causa 1 apoyado en un caso que no es el comando real - Severity: Major
* **Lens:** `egm-design` + `egm-style` (style-1-3)
* **Scope:** 69-71
* **Descripción:** "La orden literal probablemente pasa" se apoya en `bench/guard_cases.json:22` (`git diff main...HEAD`), pero el prompt real usa `origin/main...HEAD` (job.py:1483) y no hay caso para el rol aprobador. Hay dos "probablemente" apilados sobre un `guard.log` que ya no existe, y el título dice que el código "muestra cuatro causas" cuando solo una (`cwd=REPO`) está confirmada.
* **Rationale:** Añada los casos de guard o retire el "probablemente"; reescriba como "apuntan a cuatro causas; solo la del `cwd` está confirmada".

### design-1-6 El tope en líneas no acota el tamaño del prompt - Severity: Major
* **Lens:** `egm-design`
* **Scope:** 80, 163, 175, 267
* **Descripción:** `count("\n") > 400` deja pasar 400 líneas de 10 000 caracteres (lockfiles, JSON minificado, bundles). Falta tope en bytes, tratamiento de binarios (`--no-binary`/`--text`) y estimación de tokens (cada reintento de `make_spawn` re-embebe el diff; se multiplica por revisores, aprobador y rondas).
* **Rationale:** El costo declarado no está acotado.

### design-1-7 Medición de resultado sin poder estadístico ni regla de decisión - Severity: Major
* **Lens:** `egm-design` + `egm-style` (style-1-5, style-1-9)
* **Scope:** 80, 90, 122, 148-152, 209-213
* **Descripción:** "+30 puntos y ≥70 %" se alcanza con 8/20 vs 14/20 (Fisher p≈0,1), no distinguible del ruido; la línea 211 afirma sin cita que 5/20 vs 14/20 sí lo es. La detección es un `grep` de `TRUSTED_PROXY_COUNT`, así que una mención incidental cuenta. El caso es `ratelimit`/`high`, fuera del alcance "riesgo bajo". La medida de proceso usa n = 2 jobs sin regla salvo "0 refuta". "≤ 1 por job" es ambiguo (por rol o total; líneas 80 y 122 difieren), no justifica por qué 1 y no 0, y la medición posterior es opcional (148), así que la meta nunca se verifica.
* **Rationale:** Cite el método o declare el umbral como supuesto sin la frase estadística; fije la unidad y una regla de decisión.

### design-1-8 `job doctor` como error producirá falsos positivos masivos - Severity: Major
* **Lens:** `egm-design` + `egm-style` (style-1-7)
* **Scope:** 86, 120, 126, 187
* **Descripción:** Nombres `env`, `rate`, `token`, `auth`, `secret` coinciden con `tests/test_auth.py`, `docs/security.md`, `.env.example`; `tests/` y `docs/` no se excluyen y no hay forma de silenciar un falso positivo. Choca con el CUJ 1 ("`doctor` en 0 errores"), y el CUJ 2 presenta `app/security.py` sin mapear como escenario normal cuando la regla ya haría fallar `doctor`.
* **Rationale:** Excluya `tests/` y `docs/` y/o déjelo como aviso hasta medir falsos positivos; aclare los CUJ.

### design-1-9 `human_required` no tiene la lista de archivos; se evalúa tras pagar el ciclo - Severity: Major
* **Lens:** `egm-design` + `egm-style` (style-1-6)
* **Scope:** 86, 182, 187
* **Descripción:** Hoy lee solo `job["surfaces"]`/`surfaces_observed` (job.py:411-419); `unclassified_files(job)` invocará git. Se llama también desde `write_review_md` (460) y se evalúa tras revisores y aprobador (1511), así que el job se estaciona después de gastar todo. El texto dice que la condición 3 es "la única que requiere código nuevo" pero también hay `unclassified_files()` y la extensión de `cmd_doctor`.
* **Rationale:** Mueva la comprobación a la entrada de `review`, defina el cacheo y corrija la afirmación.

### design-1-10 Alternativas rechazadas sin razón técnica; faltan alternativas viables - Severity: Major
* **Lens:** `egm-design` + `egm-structural` (structural-1-2, structural-1-3)
* **Scope:** 184-185, 192, 197, 221-261
* **Descripción:** A, B, D, E, F cierran con "Rejected by author: se prefiere / se alinea"; A es circular, E repite la decisión, G remite a "la revisión de la Etapa 5" sin enlace. Ningún rechazo enlaza fuente. Faltan alternativas para las decisiones grandes: cwd del aprobador (design-1-4), `tests/` y `docs/` fijos en código "por decisión del autor" vs config, endurecer `human_required` para todos los modos, la lista de nombres sensibles de `doctor`, el Cambio 4, resumen más lectura limitada con `Read`, y un nonce aleatorio.
* **Rationale:** El estándar exige razones técnicas o de alcance concretas.

### design-1-11 Instalador (Cambio 3) sin rollback ni comprobación previa - Severity: Major
* **Lens:** `egm-design`
* **Scope:** 134, 192
* **Descripción:** No se dice si el error tras instalar revierte lo escrito (el instalador ya tiene respaldo y rollback, cli.py:82, 281-284). `git check-ignore` funciona sin el archivo, así que debe comprobarse antes de escribir. Con `--force` y `git add -f` el aviso desaparece; no se dice.
* **Rationale:** Estado a medias ante el error.

### structural-1-1 Falta sección consolidada de Risks & Mitigations - Severity: Major
* **Lens:** `egm-structural`
* **Scope:** 154-267
* **Descripción:** Los riesgos están dispersos en bullets "Falla cuando" (178, 188, 193, 200, 205, 213), seguridad en 265 y costo en 267, sin mitigación por riesgo. El tope de 400 líneas que puede estacionar jobs legítimos solo aparece como Open Question (109).
* **Rationale:** Un lector nuevo no puede responder "¿cuáles son los riesgos y cómo se mitigan?" sin recorrer el documento.

### style-1-1 "Terminado" y "limpio" sin definir en las cifras del piloto - Severity: Major
* **Lens:** `egm-style`
* **Scope:** 11, 17-18, 38
* **Descripción:** "intentados", "terminaron" y "limpios" se mezclan sin definición; no queda claro si el quinto issue (control) cuenta para G3 ("≥ 2/3").
* **Rationale:** Defina "terminado" en el glosario y diga "4 de 5 cuentan para G3; el quinto es control".

### style-1-2 El alcance no dice qué pasa con la mejora 2 condicional - Severity: Major
* **Lens:** `egm-style`
* **Scope:** 13, 19-28
* **Descripción:** "Tres de las ocho mejoras pasan a ser protocolo" cuadra con la tabla, pero la frase del alcance (núcleo 1-2, arreglos 3-5, medición 6) no menciona el estado "Condicional" de la mejora 2.
* **Rationale:** Remita a la Alternativa F.

### style-1-4 "Denegación" sin unidad de conteo - Severity: Major
* **Lens:** `egm-style`
* **Scope:** 57, 80
* **Descripción:** Se define como línea de `guard.log`, pero el Goal mide "≤ 1 denegación por job" sin decir si cuentan reintentos idénticos ni otros roles.
* **Rationale:** Fije la unidad (p. ej. líneas con rol `reviewer-*` o `approver`).

### style-1-8 Costo: cifra doble y extrapolación sin etiquetar - Severity: Major
* **Lens:** `egm-style`
* **Scope:** 114, 211
* **Descripción:** Dice "unos 8 USD" y "7,68" (20 × 2 × (0,124 + 0,068)). El costo salió de un job con 5 spawns, no de revisores sobre un diff de 400 líneas, que puede costar más por spawn.
* **Rationale:** Elija una cifra y etiquete la extrapolación.

### style-1-10 Cambio 1: párrafo "Qué" sobredimensionado y redundante - Severity: Major
* **Lens:** `egm-style` + `egm-structural` (structural-1-5)
* **Scope:** 172-173
* **Descripción:** ~200 palabras mezclan función nueva, base única `diff_text`/`diff_id`, Cambio 4, prueba y aprobador, y repiten "describen el mismo cambio". Los Cambios 3 y 4 separan sus bullets.
* **Rationale:** Divida en viñetas, con un subtítulo "Base única".

---

## Nit

* **style-1-11** (11) "debió ver" es juicio; use "no detectó".
* **style-1-12** (69) "un defecto real": diga "un defecto (`local-5`)".
* **style-1-13** (71) La afirmación de que `git diff <base>...HEAD` no muestra el cambio carece de cita de verificación (`job.py:1508`).
* **style-1-14** (73) Tres fallas apiladas en una viñeta de ~110 palabras; sepárelas.
* **style-1-15** (76) "La solución propuesta es:" con cuatro cláusulas por punto y coma; use lista.
* **style-1-16** (98) "25 archivos" puede quedar obsoleto.
* **style-1-17 / structural-1-6** (101, 217, 255) Non-Goal y "Qué queda fuera del plan técnico" duplican el mismo criterio de disparo en tres sitios. Deje una fuente. El H3 de 217 es una sección de una línea.
* **style-1-18** (108) "Bloquea la línea base" sin decisor ni opción por defecto.
* **style-1-19** (110) "un revisor no lo encontró" no identifica revisión ni checkout.
* **style-1-20 / style-1-28** (152, 211) "supuestos a calibrar" repetido; el texto sobre 20 repeticiones aparece en dos secciones.
* **style-1-21** (178) El costo de 400 líneas aparece como "Falla cuando"; muévalo a Costo (267).
* **style-1-22** (184) "Es un cambio de comportamiento declarado." es relleno.
* **style-1-23** (185) "En el piloto todos los merges ya la pedían" sin cifra ni fuente.
* **style-1-24** (188) Las dos condiciones de "Falla cuando" se solapan con la línea 186.
* **style-1-26** (198, 266) Jobs en vuelo: repetido.
* **style-1-27** (205) "Aceptado y documentado" sin indicar dónde.
* **style-1-29** (213) "el mecanismo de repetición no existe" es prerrequisito, no falla; ya está en Open Questions (113).
* **style-1-31** (265) "Ningún permiso nuevo al guard" repite el Non-Goal de 95.
* **style-1-32 / style-1-33** (63, 168) Terminología inconsistente (revisor/aprobador vs `reviewer-*`/`approver`, estaciona/NeedsHuman, orquestador/`job`); la explicación metalingüística de 63 sobra.
* **structural-1-4** (207-213) El Cambio 6 no tiene "Qué" y su primer bullet (condicional) precede a la definición de la medida.
* **structural-1-7** (116-152) Sin CUJ para el Cambio 4 (local sin remoto) ni el Cambio 5 (tope por job).
* **structural-1-8** (15-65) El glosario (~50 líneas, dos tablas) empuja el Problem a la línea 67; las filas 38 y 62 mezclan muchos términos.
* **structural-1-9 / style-1-34** (títulos, 15, 215) Encabezados y etiquetas (Pros/Cons/Reason for Rejection) en inglés con cuerpo en español, y dos H2/H3 en español. Elija una convención.
* **design-1-N1** (174, 265) `DIFF-<diff_id[:8]>` son 32 bits derivados del contenido; un nonce aleatorio es igual de barato.
* **design-1-N2** (89, 204) La meta "no excede el tope diario" no tiene comprobación.
* **design-1-N3** (73, 89, 242) No se muestra qué job superó 2 USD ni por qué 5 USD basta.
* **design-1-N5** (108-114) "Clon del piloto" bloquea la línea base pero el plan permite el fixture `bench/golden/`; diga cuál se usa.
* **design-1-N6** (186) La superficie `ratelimit` aparece solo aquí; falta decir cómo `local-5` se habría estacionado con esta config.
* **design-1-N4** (65) Referencias `~` aproximadas. Las verificadas coinciden (1483, 1508, 411, 399, 422-424, 805-811, 1148, safety.py:23) salvo `job.py:1605` (ver design-1-3).
