# Laboratorio 26 — Bubble sort con bucles anidados e índices dinámicos

**Estado:** especificación previa a implementación; no se incorpora código de ejecución ni se autoriza merge.  
**Base:** Lab 25 integrado en `main`, PR #7, merge `0455c6de2595add91b7ce7998da9123d3f8eb342`.

## Objetivo y límite

Ordenar ocho enteros **unsigned u64** mediante **dos bucles reales anidados**, con `BR`/`BR_IF` hacia atrás ejecutados efectivamente, índices variables, dirección `base + índice*8` calculada en registros, `LOAD64`/`STORE64`, comparación e intercambio condicional. No vale desenrollar las 28 comparaciones ni insertar saltos hacia atrás artificiales que no controlen iteraciones.

Se mantienen los **15 opcodes**. El intérprete en `non_lang/ir.py` resuelve `LOAD64` y `STORE64` mediante `addr = regs[i.a]`, y valida `addr <= MEMORY_SIZE - 8` (memoria de 256 bytes). Se deben comprobar igualmente los dos backends antes de aceptar equivalencia. Los datos pueden seguir incorporados al bytecode; **este laboratorio no demuestra entrada externa**.

## Corpus predeclarado, antes de medir

- Semillas fijas: `20261217` y `20261218`. **40 programas válidos por semilla** (80 en total), los mismos grupos de casos de Lab 25: todos iguales, ascendente, descendente, duplicados, `2^64-1`, y casos pseudoaleatorios deterministas.
- Mantener la misma función de generación de entradas de Lab 25, salvo cambios expresamente documentados. No cambiar semillas, corpus ni umbrales a posteriori.
- El oráculo funcional es `sorted(original_python_list)`, calculado directamente desde la lista Python original, nunca desde el resultado o bytecode generado.
- El oráculo de intercambios es el número de inversiones estrictas del arreglo original. Validar resultado, contador de intercambios, registros y memoria; documentar cualquier diferencia de estado intencional.
- Verificar `2^64-1` aisladamente en intérprete, x86-64 nativo y ARM64 nativo antes del corpus.

## Control de flujo: cobertura precomprometida

Instrumentar el **intérprete** con `on_backward_branch` o un mecanismo equivalente que cuente **saltos efectivamente tomados**, con PC origen/destino y clasificación por bucle. No basta contar instrucciones `BR` existentes.

Por cada semilla de 40 casos válidos, exigir:
- **≥35 programas** con al menos un salto hacia atrás efectivamente tomado;
- **≥30 programas** que tomen al menos un salto hacia atrás del bucle **interno** y del **externo**;
- **≥1 caso** (el descendente) que complete las 28 comparaciones y 28 intercambios esperados.

Registrar por programa `seed`, `index`, pasos IR, intercambios, saltos hacia atrás totales, saltos internos y externos, y estado de aceptación. Publicar vectores y sumas por semilla. Si la distribución del corpus impide los umbrales, informar el incumplimiento; no rebajarlos sin nueva decisión explícita.

## Presupuesto medido, no supuesto

1. Antes de fijar `max_steps` definitivo, ejecutar el caso descendente `[7,6,5,4,3,2,1,0]` y registrar **pasos reales del intérprete**. Ejecutar también el corpus completo para medir si existe un caso con más pasos que el descendente.
2. Definir `M = max(pasos_descendente, máximo_observado_corpus)`. Fijar presupuesto **B = ceil(1.5 × M)** (margen explícito del 50 %, redondeado hacia arriba) y versionar `M`, `B` y la evidencia de CI. Si el caso descendente no es el máximo, explicarlo, sin ocultar la diferencia.
3. Probar que los 80 casos válidos terminan sin agotar B. Agregar un control negativo de presupuesto (por ejemplo B insuficiente) que produzca `budget_exhausted`, no un falso éxito.
4. Distinguir siempre los **pasos medidos en el intérprete** de los backends nativos: no atribuirles contadores de pasos que no exponen.

## Control negativo de índice fuera de límites

Añadir **al menos un programa inválido intencional**, separado de los 80 válidos, que fuerce una dirección de acceso de ocho bytes fuera de `[0,248]`, por ejemplo dirección **256** en un registro de `LOAD64` o `STORE64`. Idealmente inducirlo mediante el índice del bucle, no mediante una carga directa desconectada del algoritmo.

Criterio: el intérprete debe informar **`error` / acceso fuera de límites**, y x86-64 y ARM64 nativos deben señalar **terminación de error equivalente** según el protocolo de cada backend, **sin** presentar un resultado ordenado válido. Comprobar y documentar los códigos de salida, diagnóstico disponible y ausencia de estado de éxito; no exigir igualdad de cadenas de error ni de estado parcial si el protocolo no los garantiza. Distinguir este trap de `budget_exhausted`. No incluir el control negativo en los umbrales de programas válidos.

## Evidencia y aceptación

- GitHub Actions: ejecución x86-64 nativa y ARM64 **nativa** (indicar si se usa QEMU en alguna prueba adicional).
- Log con SHA exacto del checkout, resultados de los 80 programas, métricas y vectores medidos por el intérprete, conteos de saltos realmente tomados, prueba aislada de `2^64-1`, control negativo de índice, y presupuestos M/B.
- Contrastar el oráculo Python, el conteo de inversiones y el estado completo entre intérprete y backends; validar explícitamente la semántica de error del caso inválido.
- Enviar a Claude un informe autocontenido con enlaces exactos a los trabajos y SHA. **No integrar Lab 26 en `main` sin revisión y autorización.**

## Restricciones

Esta especificación se compromete **antes** de implementar o medir Lab 26. Los números de Lab 25 (máximo 415 pasos) **no** sirven como presupuesto medido de Lab 26. El objetivo es control de flujo dinámico real, no equivalencia con una red de comparaciones fija.
