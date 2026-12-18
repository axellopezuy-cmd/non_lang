# Laboratorio 25 — Bubble sort con comparaciones fijas

## Alcance y límites

Este laboratorio verifica el ordenamiento de ocho enteros unsigned de 64 bits mediante **28 comparaciones adyacentes desenrolladas** en la IR de 15 opcodes. El programa incorpora los ocho valores al bytecode y ejecuta comparaciones, saltos condicionales, cargas, escrituras e intercambios.

**No demuestra bucles dinámicos ni saltos hacia atrás. No demuestra entrada externa de datos ni reutilización de un mismo bytecode para distintos arreglos.** No debe describirse como una aplicación general ni como evidencia de traducción universal x86-64→ARM64.

## Criterios y evidencia

- Semillas fijas: `20261217`, `20261218`; 40 programas por semilla y por arquitectura.
- Oráculo independiente: `sorted(original)` y número de inversiones de la lista original.
- Comparación de registros y memoria entre intérprete y backend nativo.
- `2^64-1` verificado por resta modular aislada.
- Umbrales por semilla: al menos 25 programas con intercambios y 100 intercambios totales.
- Presupuesto de 5000 pasos IR del intérprete. Los pasos de backends no se miden diferencialmente.
- El script imprime por programa `seed`, `index`, `swaps` y `steps`, y resume los vectores y máximos en los logs de CI.

## Corrida de aceptación medida (antes de añadir esta spec)

Checkout SHA: `f8516de573055f4d8fe529185b9d047f66e2b237`.
Run: https://github.com/axellopezuy-cmd/non_lang/actions/runs/50376639516
Jobs: [x86-64](https://github.com/axellopezuy-cmd/non_lang/actions/runs/50376639516/job/155417231262) y [ARM64 nativo](https://github.com/axellopezuy-cmd/non_lang/actions/runs/50376639516/job/155417231725).

Ambos jobs SUCCESS. En cada arquitectura, el intérprete registró:
- Semilla `20261217`: 40 programas, 38 con intercambios, 446 intercambios, máximo 397 pasos.
- Semilla `20261218`: 40 programas, 38 con intercambios, 467 intercambios, máximo 415 pasos.
- Vectores de 40 intercambios por semilla idénticos entre ambos logs y con los vectores informados antes (80/80).
- Las métricas de pasos corresponden al intérprete, no a instrumentación de los backends.

## Próximo laboratorio

Lab 26: bubble sort con **dos bucles anidados reales**, ramas hacia atrás y direcciones calculadas mediante registros. La semántica de `LOAD64`/`STORE64` en `non_lang/ir.py` utiliza `regs[i.a]` como dirección; no requiere opcodes nuevos para ese direccionamiento.
