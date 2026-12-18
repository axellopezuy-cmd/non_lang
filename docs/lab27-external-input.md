# Lab 27 — Entrada externa para la IR

**Estado:** especificación sobre el main integrado de Lab 26; implementación de Lab 27 pendiente de auditoría y validación.

## Objetivo
Ejecutar el mismo bytecode con diferentes entradas, sin regenerar instrucciones ni recompilar ejecutables, y comparar intérprete, x86-64 y ARM64.

## Alcance
No se agregan opcodes: se mantienen los 15 existentes. No se demuestra lectura general de archivos, interacción, ni traducción universal de x86-64.

## Programa e invariancia
Usar el bubble sort anidado de Lab 26, **quitando solo la inicialización de los ocho valores de entrada** mediante CONST/STORE64. Conservar la inicialización de constantes de control, el algoritmo y ambos bucles. Versionar la variante, calcular SHA-256 del bytecode serializado y verificar que sea idéntico para todas las entradas. No exigir igualdad con el bytecode de Lab 26, que contiene inicialización de datos.

## Contrato de entrada y estado
- Entrada: exactamente 64 bytes, ocho enteros unsigned de 64 bits en little-endian.
- Precarga en memoria IR: bytes 0–63; bytes 64–255 a cero. Los ocho registros empiezan en cero.
- Intérprete: parámetro opcional de memoria inicial; compatibilidad con comportamiento anterior por defecto.
- Ejecutables nativos: recibir los 64 bytes por stdin, validar longitud exacta incluyendo EOF, copiar antes del primer paso IR.
- La salida exitosa conserva **sin cambios** el protocolo actual de volcado de estado completo, incluidos ocho registros y 256 bytes de memoria; no crear un segundo canal de salida.

## Validación y errores
Longitudes 0, 63, 65 o superiores: error de entrada previo a IR, cero pasos, sin volcado que parezca éxito. La entrada debe ser bytes; un tipo incorrecto en la API del intérprete es error de interfaz. Cualquier patrón de 64 bytes es válido.

**Proceso nativo:** la longitud inválida de stdin termina con código de salida **202**, antes de ejecutar IR: **cero pasos**, sin volcado de éxito. El código 202 es distinto de la terminación normal y de los códigos de trap y presupuesto agotado.\n\n**Intérprete y verificador:** la entrada inválida tiene categoría propia `invalid_input`, distinta de `error` de ejecución y `budget_exhausted`. El verificador mapea `invalid_input` al código de proceso **202**. El tipo incorrecto en la API es error de interfaz, no una instrucción IR. Se preservan los formatos existentes de terminación y diagnóstico.\n\n**HALT:** el intérprete devuelve el valor del registro de HALT reducido a ocho bits (`registro & 255`); los ejecutables nativos salen con código de proceso **0** cuando terminan correctamente. La diferencia de envoltura no altera la comparación del estado IR ni el volcado exitoso.

## Pruebas y aceptación
- Casos fijos: todos iguales, ascendente, descendente, duplicados, extremos, ocho grandes distintos descendentes.
- Dos semillas prefijadas, 40 entradas por semilla.
- Entradas inválidas: vacío, 63 bytes, 65 bytes y tipo incorrecto en API.
- Un bytecode y un ejecutable por arquitectura para todas las entradas; hash SHA-256 invariante.
- Oráculo independiente: Python sorted aplicado a la entrada original, no a memoria ya precargada.
- Comparación diferencial del estado completo: registros y memoria, no solo los 64 bytes ordenados.
- Control de no reutilización incorrecta: dos entradas no equivalentes por permutación deben producir resultados distintos; entradas permutadas sí pueden dar la misma salida.
- El presupuesto se fundamenta en la cota exacta del algoritmo sin inicialización de datos, no en el máximo observado.
- Logs CI con SHA exacto de checkout y métricas medidas; x86-64 y ARM64.
- Regresiones obligatorias de Labs 21, 22, 23, 25 y 26 si se toca el arnés o backend.
- Ninguna modificación de main hasta cumplir los gates de Lab 26 y obtener revisión.

## Dependencias y orden
1. Corregir Lab 26: cota exacta y casos adversariales, diagnóstico completo en traps por camino de error sin alterar salida normal, regresiones 21–23, CI final en un SHA.
2. Lab 26 ya integrado en `main` mediante fast-forward, SHA `a9118cb624bed69bbe3eb572764ca45f6aa31bd7`.
3. Revisar esta especificación y luego implementar Lab 27 en rama separada.

## Fuera de alcance
Longitud variable, lectura de archivos, nuevo opcode IN, canal de salida propio, interacción con usuario, traducción general de binarios x86-64.
