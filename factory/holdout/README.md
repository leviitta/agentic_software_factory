# factory/holdout — escenarios que el builder no puede tocar

- Esta carpeta es **ruta protegida**: si un job la modifica, el gate falla y revierte el cambio.
- `factory/bin/job` ejecuta `commands.holdout` de `factory/config.json` con `HOLDOUT_DIR`
  apuntando a una copia de esta carpeta **tal como está en la rama base**, no en el branch del job.
- Escribe aquí pruebas de aceptación de alto nivel (contratos de API, flujos críticos) que
  definan "terminado" sin que el agente que implementa pueda ajustarlas para pasar.
