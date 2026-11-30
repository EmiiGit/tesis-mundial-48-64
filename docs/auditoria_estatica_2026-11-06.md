# Auditoría estática de coherencia — 6 de noviembre de 2026

Este registro **no** sustituye la reproducción remota completa ni pretende certificar modelos. Contrasta el contenido publicado del repositorio con identidades aritméticas, reglas definitorias y tablas de salida. Base numérica examinada: actualización N06 incorporada en `4c831726e84c`.

## Comprobaciones efectuadas sobre resultados versionados

1. **N04:** en los cuatro escenarios, `tasa_equipos_stakeless = tasa_equipos_ya_clasificados + tasa_equipos_ya_eliminados` y `tasa_partidos_stakeless = tasa_partidos_debilmente_stakeless + tasa_partidos_fuertemente_stakeless`. Las diferencias observadas al contrastar los CSV son numéricamente cero (dentro del redondeo). Totales de partidos J3: 49,53 % (48-real), 48,34 % (48-redraw), 44,92 % (64-confederaciones), 42,79 % (64-Elo).
2. **N05:** las tasas de oportunidad robusta estricta no superan las condicionales estrictas en ninguno de los cuatro escenarios; la dependencia intergrupal es cero en ambos escenarios de 64. Oportunidad condicional: 5,97 %, 7,40 %, 2,59 % y 3,01 %, respectivamente.
3. **N06:** `corridas_n06.csv` contiene exactamente 900 registros (300 sorteos distintos en cada escenario), todos con ventaja `host_advantage_elo=100` en su metadato de configuración. Los promedios recalculados de `cba1_elo_efectivo`, `media_gap_elo_efectivo` y `media_gap_elo_base` concuerdan numéricamente (diferencia inferior a `1e-9`) con `resumen_n06.csv` en los tres escenarios. No se confunde la métrica base secundaria con la brecha efectiva principal.
4. **Precisión guardada:** `precision.csv` contiene seis registros y todos tienen `cumple=True`; `precision_n06.csv` contiene doce y todos cumplen. Este control revisa las marcas y cantidades reportadas, **no reestima** de forma independiente los intervalos desde los sorteos de N04/N05.
5. **Identidad de escenario:** se contrastaron las seis medias principales de N06 con los nombres exactos de escenario `48_redraw_estructural`, `64_confederaciones` y `64_elo_puro`. Todas coinciden con el manuscrito previo a la revisión editorial.

## Procedencia y hashes

`Resultados/actuales/manifest.json` contiene tanto `source_sha256` (referencia del conjunto de fuentes actualizado para N06) como `source_sha256_simulacion` (preservación de la versión que generó N04/N05). El archivo anterior `verificacion_final.json` conserva en el campo `source_sha256` el valor de simulación, por lo que los dos campos denominados igual no coinciden entre esos registros. **No prueba una discrepancia en los resultados**: es una ambigüedad de metadatos que conviene aclarar tras la ejecución integral para evitar interpretaciones erróneas. No se cambió el registro de integridad ni se alteró su SHA.

## Trabajo adicional necesario para certificar el cierre

- Consultar el resultado de la ejecución completa de GitHub Actions, segundo intento (ejecución 41547499020 del repositorio de origen): `pytest`, regeneración de 900 sorteos, reproducción N04/N05, auditorías, N01–N06 con Jupyter y verificación final.
- Comparar las salidas **regeneradas** con las canónicas versionadas, especialmente archivos de integridad y metadatos de procedencia.
- Verificar antes de eliminar archivos históricos si los usan regresiones, pruebas, auditorías o hashes. En particular, conservar `Resultados/base_15_detector_puntos/` mientras `scripts/run_refined_analysis.py` dependa de esos testigos.
- Revisar el manifiesto y la consistencia con la versión del manuscrito en Overleaf antes de fusionar el PR #1.

## No inferir de estos controles

Estos chequeos no demuestran convergencia exacta MCMC, validez externa Elo–Poisson, uniformidad total de los sorteos, ausencia de falsos positivos del detector de dependencia, ni comportamiento real de los equipos. Son propiedades que requieren justificaciones separadas y que la tesis delimita explícitamente.
