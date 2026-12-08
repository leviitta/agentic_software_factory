# Informe de comprensión (Etapa 6)

Lector sin contexto (`egm-comprehension`), que solo vio el diseño `fabrica-uso-real-riesgo-bajo.md` (líneas 1..294). Sin estándar de documento y sin `GoldfishContext`. El lector no tenía herramienta de escritura; este archivo lo guardó el agente principal con el contenido entregado.

## FeatureRange (líneas 1..217)

**What this proposes**
Propone cambios para que la fábrica sirva en un repo real con trabajo de riesgo bajo, tras un piloto en ProyectoIS que no cumplió la regla G3 (2 de 4 issues limpios, hacían falta 3). El núcleo consta de dos cambios. El primero inyecta el diff completo en el prompt de revisores y aprobador, dentro de un bloque marcado como dato no confiable, con un tope de 400 líneas. Si el diff lo excede, el job se estaciona en `needs-human`. El segundo convierte «riesgo bajo» en una regla de cuatro condiciones, y cualquier archivo fuera de las superficies, `tests/` o `docs/` exige aprobación humana. Además hay tres arreglos independientes: el `.gitignore` en el instalador, la base de comparación en modo `local` y el tope de gasto por job. El último cambio es un protocolo de medición con umbrales fijados antes de empezar. No se amplía el guard ni se tocan los perfiles de agentes.

**How the existing system works, per this document**
Un orquestador (`factory/bin/job`) lanza agentes revisores y un aprobador, y un guard les permite o deniega comandos de shell según una lista cerrada. A los revisores se les ordena revisar `<base>...HEAD`. El aprobador corre con `cwd=REPO`, la copia principal del repo, así que no ve el cambio del worktree del job. El riesgo se calcula con `compute_route` y la política `human_approval` (riesgos y superficies) decide cuándo hace falta una persona. Hoy solo `auth` y `payments` la exigen, y `infra` y `data` solo suben el riesgo a `medium`. La config de ProyectoIS usa rutas de plantilla (`src/auth/`) y no `app/`, así que un archivo de seguridad queda como riesgo bajo. En modo `local`, `resolve_base_ref` intenta usar el remoto y hacer `git fetch`, y por eso falla si la rama base no está allí.

## DetailedRange (líneas 218..294)

**What this proposes**
Un orden de ejecución en cuatro pasos: (a) medida de proceso y línea base con la fábrica sin cambios, (b) PR del cambio 4 y PR independientes de los cambios 3 y 5, (c) PR del núcleo (cambios 1 y 2), (d) medición de detección posterior. Después lista once archivos con los cambios concretos. En `job.py` van `diff_text`, `UNTRUSTED_DIFF`, `unclassified_files`, la comprobación de `doctor` y el cambio en `resolve_base_ref`. En `cli.py` va la comprobación de `check-ignore` con `--force`. En `config.json` va `review.diff_max_lines`. También hay pruebas, README, documentos del piloto, archivos del repo ProyectoIS y una tarea dorada opcional. Cierra con el plan de verificación: compilación, pruebas unitarias, `selftest` y la medición E2E.

**How the existing system works, per this document**
El código vive en `factory/bin/job.py`, con `diff_id`, `observed_surfaces`, `human_required`, `cmd_doctor`, `write_review_md` y `create_worktree`. El instalador (`software_factory/cli.py`) revierte todo ante una excepción y guarda un manifiesto con los archivos instalados. Las configs existentes no reciben claves nuevas, y por eso el código usa 400 si falta la clave. El banco (`bench/run.py`, `--runs N`) repite tareas doradas y hoy solo juzga estado final y archivos tocados.

## Hallazgos

### Blocker
Ninguno. El lector pudo parafrasear todas las secciones.

### Major

1. **Contradicción sobre `doctor --check surfaces`** (línea 135 contra línea 257). La línea 135 dice que se extiende la comprobación `covered` «en lugar de crear un `--check surfaces` aparte»; la línea 257 manda documentar `doctor --check surfaces` en el README. Un lector no sabe si ese flag existe.
2. **Contradicción en la comprobación de `check-ignore`** (líneas 140 y 230 contra línea 237). Las líneas 140 y 230 usan `git check-ignore -q --no-index`; la línea 237 describe el instalador con `git check-ignore -q`, sin `--no-index`. El documento no explica qué cambia entre las dos formas. Los archivos recién escritos no están rastreados, así que da lo mismo para ellos; en `doctor` sí importa si el archivo ya está rastreado.
3. **Comportamiento de `--force` poco claro.** La línea 140 y el Goal de la línea 35 dicen que `--force` «continúa»; la línea 237 dice que solo imprime la lista como aviso; el CUJ 3 dice que `doctor` «sigue reportándolos». Falta decir si `doctor` falla (error) o solo avisa cuando el instalador se forzó. Si es error, un proyecto instalado con `--force` nunca tendrá `doctor` en 0 errores, lo que choca con el CUJ 1, que exige 0 errores.
4. **Dependencia circular o condicional entre los cambios 1 y 4.** El Cambio 1 dice que el Cambio 4 es prerrequisito en modo `local`; el Cambio 4 dice que «si la prueba no falla, el cambio se descarta». No se dice qué pasa con el Cambio 1 en modo `local` si el 4 se descarta, ni cómo se confirma que `job["base_ref"]` ya no es `origin/<base>`.
5. **La línea base de detección es a la vez obligatoria y opcional.** La línea 220 pone la «línea base de detección» en el paso (a), previo a todo; el Cambio 6 y el CUJ 6 la llaman «opcional y posterior», y el Goal de la línea 38 la lista como objetivo. Las Open Questions dicen que el clon del piloto «bloquea la línea base». Si el repo no existe y la medición es opcional, el paso (a) no puede ejecutarse tal como está escrito. Hay que decir qué parte del paso (a) es obligatoria.
6. **Bloque de prerrequisitos externos no resumido.** La línea 12 apoya el diseño en `concepts_brief.md` y `docs/piloto/cierre.md`. Las «ocho mejoras del cierre» (línea 13), la «calibración» (línea 62, 0,124 y 0,068 USD) y «brief, sección 6, paso 3» (línea 61) no se explican. Sin abrir esos archivos no se entiende de dónde salen los números.
7. **Términos propios del proyecto sin definir.** El glosario existe solo como tarea futura (línea 262, en `docs/piloto/README.md`). Quedan sin definir en el documento: **G3** (y G4 a G6); **`local-5`** (se deduce que es la pasada `local` del issue 5); **pasada, ronda, spawn, «limpio»**; **superficie** y **piso** (`high` o `medium`); **aprobador contra revisor**; **`needs-human` y `parked_kind`**; **`human_required`, `compute_route` y gate**; **modos `local`, `github` y `autonomous`**; **`job canary`, holdout, tarea dorada, clave de juez, `protected_paths` y `allowed_paths`**.

### Nit

8. **Nombre del archivo del orquestador inconsistente.** `factory/bin/job` (líneas 106 y 213) contra `factory/bin/job.py` (línea 224).
9. **Lista de nombres sensibles distinta.** El Goal de la línea 34 incluye `.env`; la línea 135 dice `env` por palabra completa tras separar por `_ - . /`. Conviene escribirlo igual en ambos sitios.
10. **Tope «blando» del gasto** (líneas 126 y 153). «Blando» nunca se define.
11. **Línea 242, «el instalador conserva `factory/config.json`, `cli.py`».** Frase vaga que parece truncada.
12. **Referencias a líneas de código (`job.py:1483`, etc.).** Útiles para quien tiene el repo, pero el lector solo con este documento no puede verificarlas. Las marcas `~` indican posiciones aproximadas y el documento no avisa de que pueden desactualizarse.
13. **CUJ 5 contra la línea 220.** Coinciden. Falta decir qué pasa si la medida de proceso refuta la causa 1 (el guard no deniega nada): si el núcleo se pospone o sigue igual.
14. **Costo de 8 USD.** Sale de 0,124 + 0,068 = 0,192 por repetición, por 40 repeticiones; el documento no muestra la cuenta.

Resumen: 0 Blocker, 7 Major, 7 Nit.
