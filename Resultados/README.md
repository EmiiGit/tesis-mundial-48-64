# Resultados: fuente vigente, auditorías y antecedentes

## Fuente de verdad para el manuscrito

**Usar exclusivamente `Resultados/actuales/` para extraer resultados numéricos de la tesis.** Corresponde al detector `informativo_v2`, ventaja de anfitrión de +100 Elo cuando corresponde y diseño de 2.000 torneos 48-real más 300 sorteos × 60 torneos por cada escenario estructural (56.000 torneos). Para N06 se utilizan los 900 sorteos sin repetir resultados deportivos.

| Qué se necesita | Archivo vigente |
|---|---|
| Parámetros, versión y diseño | `actuales/manifest.json` |
| Certificaciones de N04 y su incertidumbre | `actuales/resumen_n04.csv`, `actuales/diferencias_n04.csv`, `actuales/precision.csv` |
| Dependencia y colusión de N05 | `actuales/resumen_n05.csv`, `actuales/diferencias_n05.csv` |
| Paridad N06 | `actuales/resumen_n06.csv`, `actuales/diferencias_n06.csv`, `actuales/precision_n06.csv` |
| Repeticiones N04/N05 | `actuales/corridas_n04.csv.gz`, `actuales/corridas_n05.csv.gz` |
| Sorteos / enfrentamientos N06 | `actuales/corridas_n06.csv` |
| Integridad, ejecución y comprobaciones | `actuales/sha256.json`, `actuales/verificacion_final.json`, `actuales/ejecucion_notebooks.json`, `actuales/pruebas_automaticas.txt`, `actuales/pruebas_n06.txt` |
| Cambio de métricas N06 | `actuales/actualizacion_n06.json` |

Las métricas principales de N06 son `cba1_elo_efectivo` y `media_gap_elo_efectivo`; `media_gap_elo_base` se conserva como diagnóstico secundario.

## Auditorías (no confundir con resultados primarios)

- `auditoria_convergencia/`: comprobaciones del modelo Poisson y del MCMC.
- `auditoria_sorteos/`: diversidad y reconstrucción de sorteos. La uniformidad global no está demostrada.
- `auditoria_n05/`: intervalos, testigos de dependencia, prueba del cero robusto estricto en 64 y limitaciones del detector.
- `auditoria_n06/`: validación por sorteo, brechas de Elo efectivo, intervalos y pruebas de sensibilidad.
- `actuales/efecto_detector_emparejado.csv` y `actuales/efecto_ampliacion_emparejado.csv`: comparaciones históricas controladas; no sustituyen los resultados actuales.

## Datos históricos necesarios para regresión

`base_15_detector_puntos/` es una muestra **obsoleta para interpretar el Mundial**, pero **necesaria como testigo técnico**: `scripts/run_refined_analysis.py` lee las corridas antiguas para verificar que las semillas y el detector anterior se reproduzcan y cuantificar por separado el cambio de detector y el aumento de réplicas. **No borrar ni mezclar sus tasas con las del manuscrito.**

Antes de retirar cualquier archivo, identificar todas sus dependencias (código, pruebas, hashes, manifiestos y auditorías), garantizar la reproducción de la muestra vigente y conservar un punto de restauración en Git. Un archivo histórico no debe eliminarse por ser antiguo si participa en verificaciones de regresión.

## Reproducción y límite de validación

Consultar [el estado de validación vigente](../docs/validacion_actual.md) y el workflow de GitHub Actions. Los registros locales previos documentan seis notebooks ejecutados, pruebas y controles estadísticos. Una ejecución remota cancelada **no** cuenta como validación remota completa; comprobar siempre commit, ejecución y conclusión de GitHub Actions.

Los resultados son condicionales al modelo y al muestreo: no prueban uniformidad exacta del MCMC, ni clasificación exacta de todas las dependencias potenciales, ni predicen esfuerzos reales de las selecciones.
