# Comprehension Report (ronda 2) — docs/designs/factory-trustworthy.md

Etapa 6 (Comprehension Test). Revisor: egm-comprehension, sin estándar de documento y sin contexto adicional. FeatureRange: líneas 1..577. DetailedRange: líneas 578..739.

## Paráfrasis

### What this proposes

El documento propone endurecer la fábrica para que una persona técnica lance varios jobs en paralelo y los deje sin vigilar. Solo vale con harness `claude` o `dual` y con `run.py` como orquestador. Promete cuatro cosas:
- No fusionar si la compuerta (gate) no pudo fallar. Una gate "vacía" estaciona el job, salvo que un canario demuestre que `checks.sh` falla ante código roto.
- Un tope de gasto por job, por día y por semana. Los spawns sin costo medido cuentan con una estimación conservadora.
- Un `guard` que falla cerrado y usa una lista de permitidos de Bash por rol de agente.
- Explicar por qué un job se detuvo, con `job why` y `status --stuck`.

Además añade una aprobación humana atada a la identidad del diff (`patch_id`) y un modo `policy.autonomy: supervised|autonomous`. En `autonomous` solo auth y payments exigen aprobación humana. También cambia el modo local a fast-forward con `review.md`, hace que `init` funcione en cualquier repo git y agrega un banco de pruebas aislado (`bench/`) con agentes reales y tope de gasto. Todo se entrega en 10 PRs revertibles (0 a 9). El PR 0 es una llamada real mínima que resuelve las preguntas abiertas antes de implementar.

### How the existing system works, per this document

Un issue se convierte en un job que avanza por las etapas intake → spec → build → gate → review → approve → merge. Su estado vive en `factory/jobs/<id>/job.json`, que solo escribe `factory/bin/job.py`. `job.py` no lanza agentes. `make_spawn` arma el pedido y `run.py` lo ejecuta en hilos paralelos. Hoy `run.py` no tiene timeout y solo claude registra costo en `costs.jsonl`, aunque nada lo lee para detener un job.

La gate aprueba si `checks.sh --full` sale con 0, más un holdout opcional que se omite en silencio. Si `checks.sh` no ejecuta nada, la gate pasa. `cmd_approve` guarda `human_approval` sin identidad del diff. `do_merge` reintegra la base y sobrescribe `gate.sha`, así que se puede aprobar un diff y fusionar otro.

El hook `guard` solo protege `factory/jobs/` y los worktrees, y falla abierto. Solo claude tiene hook. Los otros cuatro harnesses dependen de una reversión posterior (`revert_paths`).

`init` solo adapta los comandos del stack, y deja `surfaces` e `implementers` con la plantilla `src/...`. En un repo con otra estructura la regla de aprobación humana no dispara. `run.py` puede terminar con `done=true` con jobs pendientes. `tick` traga las excepciones. No hay definición de "atascado".

## Hallazgos

Los términos del proyecto están casi todos definidos, y se pudo parafrasear cada sección. No hay Blockers. Los hallazgos son de autocontención y de coherencia interna.

1. **Severidad: Major.**
   **Alcance:** "riesgo alto" (Problem punto 1, G2, sección 4, CUJ 6).
   **Descripción:** el documento usa "riesgo alto" como disparador de la aprobación humana, pero nunca dice quién lo asigna a un job (spec, revisor o LLM), con qué criterio ni dónde se guarda. El Glosario define `Superficie` pero no riesgo. Sin eso, el modo `supervised` frente a `autonomous` (que quita justo el riesgo alto) no se puede evaluar de forma autónoma.

2. **Severidad: Major.**
   **Alcance:** orden de entrega, tabla del Plan Detallado (PR 1, PR 2, PR 4, PR 5).
   **Descripción:** hay dependencias que no cierran.
   - El PR 4 hace que `doctor --check autonomy` exija `checks.sh` con `fstep` y sin marcador. Pero `fstep` y el marcador los crea el PR 5, que "depende de PR 4 (precondición de `fstep`)". La dependencia se lee circular o invertida.
   - El guard del PR 1 identifica agentes con `FACTORY_AGENT`/`FACTORY_JOB`, pero esas variables las propaga `run.py` en el PR 2, y el PR 2 dice "Depende de: nada".
   - La nota parentética del PR 2 ("el guard solo protege cuando PR 1 y PR 2 están dentro") lo admite a medias. La tabla debería indicar qué comportamiento queda efectivo tras cada PR por separado.

3. **Severidad: Major.**
   **Alcance:** `parked_kind` (Glosario, secciones 2, 3, 4, 7).
   **Descripción:** los valores de `parked_kind` están repartidos y no hay una lista única. Aparecen `budget`, `gate-vacuous`, `approval`, `conflict`, `error`, `lock`, `security` y `escalate`, y el Glosario menciona además "humano" y "slot". El documento nunca explica qué dispara `security`, `escalate` o `slot`. La tabla de `job why` los agrupa sin definirlos. Tampoco dice cómo se trata un job en `needs-info`, que es una etapa y no un `parked_kind`. Lo mismo vale para "slot de concurrencia" y `alloc_slot`: el límite que los gobierna no se define.

4. **Severidad: Major.**
   **Alcance:** Overview, "las nueve piezas".
   **Descripción:** nunca se enumeran. Hay tres numeraciones distintas: G1..G9 (objetivos), secciones 1..9 del Technical Plan y PR 0..9 (diez PRs). El lector debe inferir la correspondencia. Las referencias "sección 3", "sección 5" y "sección 1" son ambiguas, porque el Plan Detallado también tiene secciones numeradas (1..17 en Target Files). Falta una tabla pieza, objetivo, sección y PR.

5. **Severidad: Major.**
   **Alcance:** términos internos del código usados sin definición o enlace: `tick`, `step()`, `fail_round`, `rounds_used`, `park_human`, `alloc_slot`, `integrity_ok`, `gate.sha`, `SCRIPT_OWNED`, `human_required`, `policy.surface_risk_floor`, `validate_tasks`, `drive()` / `Factory.drive`, `launch()`.
   **Descripción:** el Glosario cubre `spawn`, `oleada`, `gate`, `NeedsHuman` y otros, pero no estas funciones y campos. Algunos se explican de pasada (por ejemplo, `integrity_ok` "exige HEAD == gate.sha y árbol limpio"). Otros se usan sin explicación, como `fail_round` ("dispara reintentos") y `SCRIPT_OWNED`. Un lector nuevo no puede verificar las afirmaciones sin abrir el código. Basta añadir una línea de glosario por cada uno o un enlace al archivo.

6. **Severidad: Nit.**
   **Alcance:** Open Questions, encabezado.
   **Descripción:** dice "Las tres primeras las resuelve el PR 0", pero la lista tiene siete preguntas, cada una con su PR resolutor. El encabezado no lo refleja. Además, "PR 0" aparece en Problem (línea 26) antes de definirse, y solo se explica en el Plan Detallado. Falta una definición inline o en el Glosario.

7. **Severidad: Nit.**
   **Alcance:** rol "aprobador" (Problem, sección 4, `bash_allow`).
   **Descripción:** "El LLM es el único aprobador", "aprobador LLM" y "escalamiento del aprobador" usan un rol (`approver`) que no está en el Glosario. Tampoco se explica la diferencia con "reviewer". Los roles de `bash_allow` (implementer, reviewer, intake, spec-writer, approver) se presentan sin descripción propia, aunque la sección 5 dice que "agrupan a los agentes de `config.agents`".

8. **Severidad: Nit.**
   **Alcance:** Compatibilidad hacia atrás, línea 379, y `cmd_summary` en el PR 6.
   **Descripción:** las líneas viejas con `usd` nulo "se ignoran como estimadas". La frase es ambigua: puede significar que no cuentan, o que no se tratan como estimadas. `cmd_summary` dice que se muestran "no medido" y no suman. Conviene unificar la redacción.

9. **Severidad: Nit.**
   **Alcance:** sección 9, "Los casos (24)", y criterio de verificación 3.
   **Descripción:** se afirma el total de 24 casos, pero los grupos listados no permiten comprobar la suma. Falta el desglose por grupo o una referencia a `guard_cases.json`.

10. **Severidad: Nit.**
    **Alcance:** Plan Detallado, ítem 3 (`make_spawn (888)`, `run_checks (726)`, etc.).
    **Descripción:** los números de línea no indican el commit o archivo de referencia. El documento dice que la referencia estable es el nombre de la función, pero el Plan Detallado igualmente depende de las líneas.

11. **Severidad: Nit.**
    **Alcance:** línea 4, "ver `consolidated_review_report.md`".
    **Descripción:** remite a un archivo sin ruta ni enlace. Fuera del repo de revisión el lector no puede resolverlo.
