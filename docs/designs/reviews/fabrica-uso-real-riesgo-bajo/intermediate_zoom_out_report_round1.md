# Goldfish Review Report

**Target:** `docs/designs/fabrica-uso-real-riesgo-bajo.md` (archivo completo)

Etapa 8 (Intermediate Zoom Out). Modo REVIEW. Contexto: `zoom_out_report.md`, `critic_report.md`, `comprehension_report.md`. No se repiten hallazgos ya resueltos o aceptados en la Etapa 5.

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-zoom-out` | completed |

## Veredicto

0 Blocker, 3 Major, 5 Nit. Las adiciones son en general sanas: la tabla de Risks, el nonce y `diff_max_bytes` cierran hallazgos previos reales a bajo costo. Nada de lo agregado contradice los Non-Goals (guard y perfiles intactos, revisión adversarial sigue condicional). Lo débil: una salida sin mecanismo, un `parked_kind` nuevo que duplica los existentes y un orden de gasto que ya podría evitarse.

Nota: los números de línea de `job.py` en este checkout están desplazados respecto de `c71ecf7` (p. ej. `human_required` está en 424, no ~411).

## Prioritized Findings (Blockers -> Major -> Nits)

### La salida «subir el tope y relanzar» de `diff_size` no existe en el código (falso compromiso) - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** CUJ 4 (Then), Cambio 1 «Salida de `diff_size`», Risks fila 1, Target File 1 (`NEXT_ACTION["diff_size"]`)
* **Discrepancy Description**: El diseño ofrece tres salidas: `job feedback`, `job reject` o «subir el tope en la config y relanzar». `cmd_resume` solo acepta `("budget","quota")` (`job.py:1940`) y `_require_park` rechaza cualquier otro kind. La tercera salida no tiene comando. Tampoco se dice si `feedback` reentra a la etapa de revisión y vuelve a comprobar el tope.
* **Rationale & Recommendation**: Quita la tercera salida y di que un cambio de tope aplica al siguiente intento tras `feedback`. Ampliar `cmd_resume` a `diff_size` es superficie nueva para un caso raro. Aclara el reingreso de `feedback`.

### `parked_kind="diff_size"` más un caso especial en `cmd_approve` duplica los kinds existentes - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Cambio 1 «Salida de `diff_size`», Target File 1, prueba 4(b), glosario `needs-human`
* **Discrepancy Description**: `NEXT_ACTION` ya mapea `escalate`, `blocked`, `error` y `security` a «`job feedback` o `job reject`» (`job.py:2002-2012`). `cmd_approve` (1815-1834) acepta hoy cualquier job `needs-human` con `GATE: PASS` e `integrity_ok`, sea cual sea el kind, así que `escalate` y `blocked` también se pueden aprobar. El diseño tapa el hueco solo para el kind nuevo.
* **Rationale & Recommendation**: Opción más barata: que `cmd_approve` exija `parked_kind == "approval"` (una línea, cierra el hueco para todos). O estacionar con el kind `blocked` existente y un motivo. Si `diff_size` se queda, justifica por qué necesita kind propio: hoy suma un kind, una entrada de `NEXT_ACTION`, una rama en `cmd_approve`, una en `job why` y el CUJ 4.

### Cambio 2 paga todo el ciclo de revisión antes de pedir persona - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Cambio 2 «Cuándo interviene la persona» y «Qué» (`unclassified_files` al entrar en revisión)
* **Discrepancy Description**: `unclassified` ahora se calcula al entrar en la etapa de revisión, es decir, cuando ya se sabe que hace falta persona. Aun así se lanzan todos los revisores y el aprobador, justificado con «el costo de revisar antes no se pierde».
* **Rationale & Recommendation**: Para jobs de riesgo bajo «sin clasificar», un estacionamiento temprano en el mismo punto que `diff_size` cuesta el mismo código y ahorra 3 a 5 spawns (0,12 a 0,19 USD cada uno). Si el autor quiere conservar el ciclo completo, que lo declare como decisión deliberada (el `review.md` alimenta a la persona), no como «no se pierde». Es Major porque el diseño ya tiene el dato que evita el gasto.

### Alternativas H, I, J y filas de Risks repiten decisiones ya tomadas - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Alternativas H, I, J; Risks filas 3, 4 y 8
* **Discrepancy Description**: H repite la pregunta abierta 2 y la viñeta «Aprobador» del Cambio 1. J repite lo ya dicho en Goals y Cambio 2 («la regla se declara para `supervised`»). I es una decisión legítima. Las filas 3, 4 y 8 de Risks reformulan frases de Cambio 1 y 2 sin añadir mitigación.
* **Rationale & Recommendation**: Reduce H a una frase en el Cambio 1, conserva I, baja J a una línea de Non-Goals y deja en Risks solo filas con mitigación no dicha arriba.

### Dos topes (`diff_max_lines` y `diff_max_bytes`), ambos supuestos - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Goals (línea 91), Cambio 1 «Tope», Target File 3, Open Questions «Topes del diff»
* **Discrepancy Description**: Los diffs del piloto fueron de 26 a 69 líneas y los dos números son supuestos. Un solo tope en bytes cubriría el caso del lockfile que justificó el segundo, con una clave, una ruta de código, un caso de prueba y una línea de README menos.
* **Rationale & Recommendation**: Se acepta si el autor prefiere líneas por legibilidad (Critic y Comprehension pidieron los bytes). Si se conservan ambos, di cuál se espera que dispare primero.

### Nonce: detalle de implementación repetido - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Cambio 1 «Texto no confiable», Target File 1, prueba 4(b), NFR Seguridad
* **Discrepancy Description**: `UNTRUSTED_DIFF` y `secrets.token_hex(8)` aparecen en Cambio 1, en Target File 1 y en las pruebas. El nonce es barato y correcto.
* **Rationale & Recommendation**: Nómbralo una vez en el Cambio 1 y quítalo de Target File 1. Además, `diff_text` y `diff_id` deben compartir un único helper de merge-base (`job.py:486-492`) en vez de repetir la llamada, ya que el diseño exige la misma base.

### CUJs 7 y 8 prueban configuración o duplican pruebas - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** CUJ 7, CUJ 8, Cambio 5
* **Discrepancy Description**: CUJ 7 es real pero repite la prueba 4(e). CUJ 8 verifica que un valor de config de 5 no corta un job de 3,4 USD, es decir, el valor por defecto ya existente (`safety.py:23`); `parked_kind=budget` y `job raise-budget` también son código existente. El Cambio 5 dice «solo config» y «sin comprobación nueva», así que no hay nada nuevo que verificar. Además, «3,4 USD» no coincide con los 3,42 USD del Cambio 5.
* **Rationale & Recommendation**: Quita el CUJ 8 o redáctalo como comprobación manual de config. Conserva el CUJ 7 y cita la prueba 4(e).

### Non-Goals repiten lo dicho en otras secciones - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Non-Goals viñetas 4, 5 y 6
* **Discrepancy Description**: Ninguna adición contradice los Non-Goals. El estacionamiento `diff_size` amplía el alcance hacia un kind nuevo de la máquina de estados (ver hallazgo 2), pero responde al Blocker design-1-1, por lo que no es scope creep. Las viñetas sobre `low_risk_max_files`/`per_job_usd_by_risk`, el revisor adversarial y los puntos de protocolo repiten la tabla de mejoras y las Alternativas D, F y G.
* **Rationale & Recommendation**: Deja los Non-Goals como lugar único y quita las repeticiones en otras secciones.

## Verificado y correcto

* `unclassified_files` calculado una vez al entrar en revisión solo cachea la lista; no mueve el estacionamiento (ver hallazgo 3).
* `human_required` lee solo `job["surfaces"]` y `job["surfaces_observed"]` (`job.py:428`); agregar `job["unclassified"]` sigue el mismo patrón.
* `write_review_md` ya llama a `human_required` y `diff_id`, así que puede listar los archivos sin cableado nuevo.
* Cambio 4 es correcto: `base_ref()` ya distingue el modo (`job.py:435-437`) y `resolve_base_ref(fetch=True)` está en 818; es una condición de una línea.


## Resolución (aplicada por el autor delegando)

*   Major 1: aplicado. `job resume` acepta `diff_size`.
*   Major 2: contestado. `parked_kind == "approval"` rompe el estacionamiento por política (`"blocked"`, `job.py:1514`) y `escalate`; se mantiene el rechazo solo para `diff_size`, con la razón en el Cambio 1.
*   Major 3: aceptado como compromiso; documentado como Alternativa K y en el Cambio 2.
*   Nit: aplicados el helper `merge_base(job)` y la cifra del CUJ 8 (3,42 USD). Declinados los demás (dos topes, nonce repetido, CUJ 7, Non-Goals, filas de Riesgos), sin impacto en el alcance.
