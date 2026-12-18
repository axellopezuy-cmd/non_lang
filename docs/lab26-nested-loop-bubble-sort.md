# Laboratorio 26 — Bubble sort con bucles anidados e índices dinámicos

**Estado:** especificación previa a implementación; no se incorpora código de ejecución ni se autoriza merge.  
**Base:** Lab 25 integrado en `main`, PR #7, merge `0455c6de2595add91b7ce7998da9123d3f8eb342`.

## Objetivo y límite

Ordenar ocho enteros **unsigned u64** mediante **dos bucles reales anidados**, con `BR`/`BR_IF` hacia atrás ejecutados efectivamente, índices variables, dirección `base + índice*8` calculada en registros, `LOAD64`/`STORE64`, comparación e intercambio condicional. No vale desenrollar las 28 comparaciones ni insertar saltos hacia atrás artificiales que no controlen iteraciones.

Se mantienen los **15 opcodes**. El intérprete en `non_lang/ir.py` resuelve `LOAD64` y `STORE64` mediante `addr = regs[i.a]`, y valida `addr <= MEMORY_SIZE - 8` (memoria de 256 bytes). Se deben comprobar igualmente los dos backends antes de aceptar equivalencia. Los datos pueden seguir incorporados al bytecode; **este laboratorio no demuestra entrada externa**.

## Corpus predeclarado, antes de medir

- Semillas fijas: `20261217` y `20261218`. **40 programas válidos por semilla** (80 en total), los mismos grupos de casos de Lab 25: todos iguales, ascendente, descendente, duplicados, `2^64-1`, y casos pseudoaleatorios deterministas. **Agregar obligatoriamente el caso descendente con duplicados `[7,7,5,5,3,3,1,1]`** y mantener el caso extremo `[2^64-1,0,1,2^64-1,9,2,3,4]` en ambas semillas; si para conservar 40 programas se reemplaza un caso aleatorio, documentar el índice reemplazado antes de medir.
- Mantener la misma función de generación de entradas de Lab 25, salvo cambios expresamente documentados. No cambiar semillas, corpus ni umbrales a posteriori.
- El oráculo funcional es `sorted(original_python_list)`, calculado directamente desde la lista Python original, nunca desde el resultado o bytecode generado.
- El oráculo de intercambios es el número de inversiones estrictas del arreglo original. Validar resultado, contador de intercambios, registros y memoria; documentar cualquier diferencia de estado intencional.
- Verificar `2^64-1` aisladamente en intérprete, x86-64 nativo y ARM64 nativo antes del corpus.

## Control de flujo: cobertura precomprometida

Instrumentar el **intérprete** con `on_backward_branch` o un mecanismo equivalente que cuente **saltos efectivamente tomados**, con PC origen/destino y clasificación por bucle. No basta contar instrucciones `BR` existentes.

Por cada semilla de 40 casos válidos, exigir:
- **No se permite salida anticipada basada en una bandera de intercambios; la estructura debe ser la clásica de 28 comparaciones.** Cada uno de los 40 programas válidos por semilla debe ejecutar ≥20 saltos hacia atrás tomados**, de los cuales **≥15** deben pertenecer al bucle interno y **≥5** al externo; no basta contar programas que tengan algún salto.
- En la estructura clásica sin salida anticipada, el bucle interno realiza 28 comparaciones y toma **21 saltos de repetición** (6+5+4+3+2+1+0); el externo toma **6**, total **27 saltos hacia atrás por programa**. Estos conteos son la referencia estructural, sujetos a la ubicación real de las ramas en la implementación. La instrumentación debe medirlos y verificar que las ramas sean del algoritmo, no saltos artificiales.
- **≥1 caso** (el descendente) que complete las 28 comparaciones y 28 intercambios esperados.

Registrar por programa `seed`, `index`, pasos IR, intercambios, saltos hacia atrás totales, saltos internos y externos, y estado de aceptación. Publicar vectores y sumas por semilla. Si la distribución del corpus impide los umbrales, informar el incumplimiento; no rebajarlos sin nueva decisión explícita.

## Presupuesto medido, no supuesto

1. **Cota teórica independiente de las semillas:** para ocho elementos, el bubble sort sin salida anticipada realiza exactamente **28 comparaciones** (7+6+5+4+3+2+1) y a lo sumo **28 intercambios** (arreglo estrictamente descendente). La cantidad exacta de *instrucciones IR* no puede calcularse sin conocer el cuerpo del bucle y su prólogo: cada comparación, intercambio, actualización de índices y rama puede costar varias instrucciones. **Antes de ejecutar el corpus**, una vez escrito el código en otra rama, derivar y versionar la cota de pasos IR `T = C_init + 28*C_compare + 28*C_swap + C_loop_control + C_exit`, sustituyendo cada término por el conteo de instrucciones de las rutas concretas. Incluir el costo de las comprobaciones fallidas de salida de bucle y el armado de constantes. Esta derivación estática es obligatoria y no puede ajustarse después de ver las medidas.
2. Medir en el intérprete el descendente `[7,6,5,4,3,2,1,0]`, el descendente con duplicados `[7,7,5,5,3,3,1,1]`, el caso de extremos y los 80 programas válidos. Registrar `M = máximo_observado` y comprobar **`M <= T`**. Si falla, el modelo estático o el programa están equivocados: no ampliar silenciosamente la cota.
3. Fijar **`B = ceil(1.5 × T)`** (50 % de margen sobre la cota **teórica**, no sobre el máximo empírico). Registrar `T`, `M`, `B`, la fórmula expandida y el SHA de la implementación. Si se modifica el programa, recalcular `T` antes de volver a medir.
4. Comprobar que los 80 programas válidos terminan dentro de `B`. Distinguir los pasos medidos del intérprete de los contadores no disponibles de los backends nativos.
5. **Control negativo de no terminación:** un programa IR intencionalmente no terminante con un salto hacia atrás tomado indefinidamente, con exactamente el mismo presupuesto `B` que los 80 programas válidos, debe producir `budget_exhausted` en intérprete y terminación equivalente de presupuesto en ambos backends; verificar que no se confunda con `error` de memoria ni con un `HALT` válido. Comprobar los mecanismos de terminación/diagnóstico de cada backend antes de declarar equivalencia.

## Control negativo de índice fuera de límites

Añadir **dos controles de frontera**, separados de los 80 válidos: **dirección 248, última válida**, y **dirección 249, primera inválida**, para accesos de ocho bytes. La condición real del intérprete es `addr > MEMORY_SIZE - 8` con `MEMORY_SIZE=256`; por tanto, **252 y 253 no son el par correcto** (ambas direcciones son inválidas). Probar ambas direcciones en registro para `LOAD64` y `STORE64`, preferentemente obtenidas mediante índice calculado. El control de dirección 248 debe completar la operación correctamente; el de 249 debe provocar error, sin acceso válido.

Criterio: para dirección 249, el intérprete debe informar **`error` / acceso fuera de límites**, y x86-64 y ARM64 nativos deben señalar **terminación de error equivalente** según el protocolo de cada backend, **sin** presentar un resultado ordenado válido. Comprobar y documentar los códigos de salida, diagnóstico disponible y ausencia de estado de éxito; no exigir igualdad de cadenas de error ni de estado parcial si el protocolo no los garantiza. Distinguir este trap de `budget_exhausted`. No incluir el control negativo en los umbrales de programas válidos.

## Evidencia y aceptación

- GitHub Actions: ejecución x86-64 nativa y ARM64 **nativa** (indicar si se usa QEMU en alguna prueba adicional).
- Log con SHA exacto del checkout, resultados de los 80 programas, métricas y vectores medidos por el intérprete, conteos de saltos realmente tomados, prueba aislada de `2^64-1`, controles de frontera 248/249, control de no terminación, y presupuestos T/M/B.
- Contrastar el oráculo Python, el conteo de inversiones y el estado completo entre intérprete y backends; validar explícitamente la semántica de error del caso inválido.
- Enviar a Claude un informe autocontenido con enlaces exactos a los trabajos y SHA. **No integrar Lab 26 en `main` sin revisión y autorización.**

## Restricciones

Esta especificación se compromete **antes** de implementar o medir Lab 26. Los números de Lab 25 (máximo 415 pasos) **no** sirven como presupuesto medido de Lab 26. El objetivo es control de flujo dinámico real, no equivalencia con una red de comparaciones fija.
