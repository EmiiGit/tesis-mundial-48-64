# Estado de validación de la tesis (N01–N06)

**Versión computacional de referencia:** rama `analysis/precision-300-draws`, actualización N06 incorporada originalmente en el commit `4c831726e84ca4d677d0f1e47102153cce534f39`. Los cambios posteriores exclusivos de documentación no modifican la muestra ni los indicadores.

**Fuente numérica canónica:** [`Resultados/actuales/`](../Resultados/README.md). `Resultados/base_15_detector_puntos/` contiene una especificación anterior que permite reproducir comparaciones metodológicas.

## Evidencia guardada en la rama

| Componente | Evidencia verificable | Alcance |
|---|---|---|
| N01 (Elo/Poisson) | `Resultados/auditoria_convergencia/n01_moment_checks.csv` y notebook | Comprobaciones del modelo bajo su calibración |
| N02 (grupos) | `tests/test_modelo_y_motor.py`, `tests/test_escenarios.py`, notebook | Fixture, reglas de grupo y desempates implementados |
| N03 (torneo y MCMC) | `Datos/diseno/sorteos_60.json`, `Resultados/auditoria_sorteos/`, `Resultados/actuales/validacion_900_sorteos.csv` | 300 sorteos válidos y distintos por escenario, con diagnósticos de mezcla; no prueba uniformidad exacta |
| N04 (stakeless) | `Resultados/actuales/resumen_n04.csv`, `precision.csv` | 2.000 torneos 48-real, 300 × 60 en cada escenario estructural; seis controles de precisión cumplidos |
| N05 (dependencia y colusión) | `Resultados/actuales/resumen_n05.csv`, `Resultados/auditoria_n05/`, `docs/auditoria_precision_N04_N05.md` | Tasas del detector y auditoría de precisión; no son tasas de conducta real ni de dependencia exacta |
| N06 (paridad) | `Resultados/actuales/resumen_n06.csv`, `precision_n06.csv`, `actualizacion_n06.json`, `Resultados/auditoria_n06/` | Dos métricas principales de Elo efectivo; 900 sorteos y 79.200 enfrentamientos; doce controles retrospectivos cumplidos |
| Pruebas y notebooks | `Resultados/actuales/pruebas_automaticas.txt`, `pruebas_n06.txt`, `ejecucion_notebooks.json` | 34 pruebas generales locales, 25 pruebas específicas registradas para N06; los seis notebooks terminaron bien en ejecución IPython previa |

Las cifras y archivos son **registros de verificaciones anteriores**, no sustituyen una nueva ejecución completa de todo el proyecto en el commit vigente.

## Validación remota en GitHub Actions

La ejecución 45629490997 aprobó la validación N01–N06 el 25 de noviembre de 2026 sobre el commit de origen `2a76508d5e9f33a5aa01f0b5bdf7265514affde5`. El registro de ejecución se conserva en el repositorio privado de origen. La definición se incluye en la [plantilla de GitHub Actions](github-actions/final_analysis.yml).

## Qué queda por decidir, después de la validación

1. Revisar que la versión final del PDF de Overleaf y el código citado sean coherentes. Los archivos de `manuscrito/` son fragmentos para integración, no la tesis completa.
2. Mantener `base_15_detector_puntos/` como regresión histórica **mientras** `run_refined_analysis.py` la necesite. No quitar la muestra anterior antes de sustituir esa comprobación por un testigo equivalente.
3. Posibles extensiones, **no bloqueantes**: examinar exactamente los casos de dependencia sin testigo explícito de N05; evaluar una definición robusta no estricta de oportunidad; estudiar sensibilidad a ratings y calibración; fortalecer diagnósticos MCMC. Ninguna de ellas debe confundirse con un error demostrado en los resultados actuales.

## Limitaciones que deben conservarse

- En N04 «competitivo» significa no certificado como clasificado o eliminado por el detector conservador.
- En N05 la dependencia intergrupal mide **posibilidad detectada**; la auditoría diagnóstica dejó ocho casos marcados sin testigo dentro de una grilla finita, y eso no demuestra ni su falsedad ni su realización.
- La colusión medida es una **oportunidad condicional estricta**, no un pacto observado.
- Los IC95% cuantifican incertidumbre Monte Carlo **condicional a los supuestos**; no incorporan incertidumbre de Elo/modelo ni prueban uniformidad e independencia perfectas del MCMC.
- N06 mide paridad **ex ante**, no probabilidades observadas de victoria.

Documentación de detalle: [detector y 60 torneos por sorteo](mejora_detector_y_60.md), [auditoría N04/N05](auditoria_precision_N04_N05.md), [auditoría N06](auditoria_N06.md) y [diseño anterior, solo histórico](validacion_base_15.md).
