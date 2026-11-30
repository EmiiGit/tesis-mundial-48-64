# Validación actual de N01–N06 — 29/10/2026

## Estado y alcance

La corrida completa contiene **15.500 torneos**: 2.000 con grupos reales y 4.500 por escenario estructural. N04 y N05 usan exactamente los mismos torneos. N06 usa los mismos 900 sorteos estructurales. Todos aplican +100 Elo sólo cuando participa exactamente un anfitrión; no se alteran los ratings base.

Se publican los grupos completos, semillas de sorteo y de torneo, resultados, intervalos y piloto. No hay semillas de torneo repetidas en la muestra principal ni filas duplicadas por escenario/sorteo/repetición. Las 900 particiones se regeneraron con N03 y todas pasaron sus restricciones; dentro de cada escenario hay 300 particiones distintas incluso ignorando etiquetas y posiciones.

El workflow anterior se canceló al alcanzar cinco horas antes de guardar resultados. Se incorporó un motor agregado que conserva las extracciones Poisson y las definiciones por puntos. Se contrastó contra el motor detallado: 16 torneos completos en cuatro escenarios y las 81 historias W/D/L de J1–J2 en cinco contextos/formato. Las 24 pruebas pytest pasaron; las suites internas de N01–N03 también se ejecutaron. N06 compara su agregación rápida con el módulo detallado.

El entorno local impide abrir sockets de Jupyter. Las celdas de N01–N06 se ejecutaron con IPython, un proceso limpio por notebook, con salidas reales guardadas. Esto prueba la ejecución de las celdas, no el transporte de Jupyter. El workflow actualizado ejecuta además nbclient en GitHub y conserva resultados/checkpoints aun ante fallo. La ejecución estándar de Jupyter también finalizó correctamente en GitHub: run 40825660839 (ejecución 40825660839 del repositorio de origen), sobre el commit `96b88c34aea4b4482917b47c92e8339755e854d7`. Pasaron pruebas, regeneración de sorteos, corrida, piloto, seis notebooks y verificación final. El registro está en `Resultados/actuales/validacion_github.json`; los artefactos del run contienen las salidas de Jupyter.

## Precisión actual

Los márgenes siguientes usan t para medias y Welch para diferencias. El sorteo es la unidad independiente estructural; no se usan 4.500 observaciones independientes. Los seis objetivos se cumplen.

| estimando | metrica | objetivo | semiancho | cumple |
| --- | --- | --- | --- | --- |
| 48_grupos_reales | tasa_partidos_stakeless | 0.005000 | 0.003083 | True |
| 48_grupos_reales | weighted_stakeless_equipo | 0.003000 | 0.001352 | True |
| 64_confederaciones - 48_redraw_estructural | tasa_partidos_stakeless | 0.005000 | 0.004742 | True |
| 64_elo_puro - 48_redraw_estructural | tasa_partidos_stakeless | 0.005000 | 0.004817 | True |
| 64_confederaciones - 48_redraw_estructural | weighted_stakeless_equipo | 0.003000 | 0.001980 | True |
| 64_elo_puro - 48_redraw_estructural | weighted_stakeless_equipo | 0.003000 | 0.002081 | True |

0,005 corresponde a 0,5 puntos porcentuales en una tasa; 0,003 se expresa en unidades del índice ponderado. Los objetivos son decisiones de precisión del proyecto, adoptadas durante la auditoría. El 95% es cobertura nominal marginal, no probabilidad de que cada torneo esté dentro del intervalo ni validación del modelo. Dado que el tamaño histórico se revisó usando precisión observada, no se afirma una garantía exacta de cobertura secuencial. El último lote se fijó antes de observar sus resultados.

## De dónde salen 2.000, 300 y 15

500 torneos fijos y 50×15 estructurales fueron tamaños operativos iniciales. Históricamente se ampliaron las corridas para reducir semianchos; 200 sorteos no alcanzaron entonces ambos contrastes de partidos stakeless y se añadió un lote de 100. La corrida vigente se verifica de nuevo; sus valores no deben reemplazarse por los de otro modelo o ejecución.

El seguimiento **recalculado de la corrida actual** es:

| tipo | tamano | comparacion | metrica | estimacion | semiancho |
| --- | --- | --- | --- | --- | --- |
| grupos_fijos | 500 | 48-real | tasa_partidos_stakeless | 0.420750 | 0.006224 |
| grupos_fijos | 500 | 48-real | weighted_stakeless_equipo | 0.167912 | 0.002710 |
| grupos_fijos | 1000 | 48-real | tasa_partidos_stakeless | 0.421542 | 0.004328 |
| grupos_fijos | 1000 | 48-real | weighted_stakeless_equipo | 0.167865 | 0.001896 |
| grupos_fijos | 2000 | 48-real | tasa_partidos_stakeless | 0.420958 | 0.003083 |
| grupos_fijos | 2000 | 48-real | weighted_stakeless_equipo | 0.167619 | 0.001352 |
| sorteos | 50 | 64_confederaciones - 48-redraw | tasa_partidos_stakeless | 0.041722 | 0.011743 |
| sorteos | 50 | 64_confederaciones - 48-redraw | weighted_stakeless_equipo | -0.006514 | 0.005024 |
| sorteos | 50 | 64_elo_puro - 48-redraw | tasa_partidos_stakeless | 0.011264 | 0.011592 |
| sorteos | 50 | 64_elo_puro - 48-redraw | weighted_stakeless_equipo | -0.021374 | 0.004925 |
| sorteos | 200 | 64_confederaciones - 48-redraw | tasa_partidos_stakeless | 0.042378 | 0.005644 |
| sorteos | 200 | 64_confederaciones - 48-redraw | weighted_stakeless_equipo | -0.007123 | 0.002366 |
| sorteos | 200 | 64_elo_puro - 48-redraw | tasa_partidos_stakeless | 0.017576 | 0.005755 |
| sorteos | 200 | 64_elo_puro - 48-redraw | weighted_stakeless_equipo | -0.017589 | 0.002540 |
| sorteos | 300 | 64_confederaciones - 48-redraw | tasa_partidos_stakeless | 0.043123 | 0.004742 |
| sorteos | 300 | 64_confederaciones - 48-redraw | weighted_stakeless_equipo | -0.006867 | 0.001980 |
| sorteos | 300 | 64_elo_puro - 48-redraw | tasa_partidos_stakeless | 0.019775 | 0.004817 |
| sorteos | 300 | 64_elo_puro - 48-redraw | weighted_stakeless_equipo | -0.016802 | 0.002081 |

La revisión a posteriori de prefijos no convierte 2.000 ni 300 en mínimos. Se conservan los tamaños acordados porque cumplen y aprovechan la precisión de los torneos generados.

15 fue una elección operativa para representar múltiples resultados deportivos por armado de grupos. La cantidad no se obtuvo mediante una optimización. La varianza de una media estructural es (varianza entre sorteos + varianza deportiva/R)/D; promediar por sorteo conserva ambos componentes en el error estándar.

## Piloto independiente de repeticiones

Se utilizaron 60 sorteos de control por escenario (ajenos a los 300 principales), con 60 torneos por sorteo. Las comparaciones 5/10/15/30/60 son prefijos anidados: la diferencia contra 60 se analiza emparejada por sorteo. Se estimó la varianza deportiva media y la varianza entre sorteos mediante momentos, truncando a cero estimaciones negativas del componente entre sorteos. Las proyecciones son aproximaciones de planificación, no nuevos intervalos observados de la muestra principal.

| escenario | metrica | fraccion_var_deportiva | diferencia_vs_60 | delta_ic95_inf | delta_ic95_sup |
| --- | --- | --- | --- | --- | --- |
| 48_redraw_estructural | tasa_partidos_stakeless | 0.803851 | -0.004259 | -0.008534 | 0.000016 |
| 48_redraw_estructural | weighted_stakeless_equipo | 0.898540 | -0.002535 | -0.004155 | -0.000914 |
| 64_confederaciones | tasa_partidos_stakeless | 0.403917 | -0.002405 | -0.007316 | 0.002507 |
| 64_confederaciones | weighted_stakeless_equipo | 0.395040 | -0.000807 | -0.003159 | 0.001545 |
| 64_elo_puro | tasa_partidos_stakeless | 0.475954 | 0.000156 | -0.006016 | 0.006329 |
| 64_elo_puro | weighted_stakeless_equipo | 0.435313 | -0.000346 | -0.002745 | 0.002053 |

Con R=15, el componente deportivo representa alrededor del 80% de la varianza de la media por sorteo de partidos stakeless en 48-redraw y 40–48% en 64; en el índice ponderado, aproximadamente 90% y 40–44%, respectivamente. Por eso **no está agotada la variabilidad deportiva**.

En 48-redraw el índice ponderado del prefijo de 15 difiere del de 60 en −0,002535, IC95% emparejado [−0,004155; −0,000914]. Es una señal exploratoria entre varias comparaciones, no una prueba de sesgo del estimador ni de que deban modificarse retrospectivamente las muestras. Tampoco demuestra equivalencia dentro de ±0,003. El resto de los contrastes principales del piloto incluye cero, lo que por sí solo no demuestra convergencia.

**Decisión:** mantener 300×15 para las medias y diferencias globales acordadas, porque la corrida principal cumple los objetivos usando incertidumbre por sorteo. No declarar 15 óptimo ni suficiente para estimar con gran precisión cada sorteo individual. Si la tesis pasa a estudiar configuraciones concretas, habrá que fijar otro objetivo y aumentar R. El piloto no demuestra un óptimo de costo; con el motor más rápido, conviene revisar la asignación de presupuesto antes de nuevas campañas.

## Resultados principales

### N04

| escenario | tasa_equipos_stakeless | tasa_equipos_ya_clasificados | tasa_equipos_ya_eliminados | tasa_partidos_debilmente_stakeless | tasa_partidos_fuertemente_stakeless | tasa_partidos_stakeless | weighted_stakeless_equipo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 48_grupos_reales | 0.286469 | 0.286281 | 0.000188 | 0.268979 | 0.151979 | 0.420958 | 0.167619 |
| 48_redraw_estructural | 0.256097 | 0.255972 | 0.000125 | 0.300324 | 0.105935 | 0.406259 | 0.162592 |
| 64_confederaciones | 0.311580 | 0.155931 | 0.155649 | 0.275604 | 0.173778 | 0.449382 | 0.155725 |
| 64_elo_puro | 0.289035 | 0.145115 | 0.143920 | 0.274000 | 0.152035 | 0.426035 | 0.145790 |

### N05

| escenario | tasa_equipos_dependencia_intergrupal | tasa_partidos_colusion_condicional_estricta | tasa_partidos_colusion_robusta_ex_ante | tasa_partidos_con_dependencia_intergrupal |
| --- | --- | --- | --- | --- |
| 48_grupos_reales | 0.627010 | 0.035917 | 0.021458 | 0.755271 |
| 48_redraw_estructural | 0.653106 | 0.044833 | 0.028565 | 0.796509 |
| 64_confederaciones | 0.000000 | 0.009125 | 0.000000 | 0.000000 |
| 64_elo_puro | 0.000000 | 0.010597 | 0.000000 | 0.000000 |

### N06

| escenario | cba1_elo_efectivo | media_gap_elo_base |
| --- | --- | --- |
| 48_redraw_estructural | 0.517785 | 225.754537 |
| 64_confederaciones | 0.522973 | 225.220139 |
| 64_elo_puro | 0.475959 | 198.792431 |

La tasa de partidos stakeless es 40,626% en 48-redraw, 44,938% en 64-conf y 42,603% en 64-Elo. En 48 predomina ampliamente la clasificación asegurada; en 64 se reparten casos entre clasificación y eliminación. El ponderado baja a pesar de aumentar la frecuencia de partidos stakeless. No corresponde repetir sin matices que la frecuencia «cambia poco».

En N05 la dependencia intergrupal de 64 es exactamente cero por la regla top-2. La oportunidad condicional estricta existe en los tres escenarios. La robusta ex ante aparece en 48 y no en las corridas de 64. El cero empírico de esta última no se presenta como prueba de imposibilidad. Los umbrales de precisión de N04 no certifican todas las métricas de N05.

En N06, CB1A efectivo empeora ligeramente en 64-conf frente a 48-redraw (0,522973 frente a 0,517785) y mejora en 64-Elo (0,475959). El gap Elo base es 225,220; 225,755 y 198,792, respectivamente. Su casi igualdad entre 64-conf y 48-redraw no contradice CB1A: la transformación logística no es lineal y CB1A incorpora el ajuste por anfitrión. El contraste directo entre las dos composiciones de 64 respalda la relevancia de la selección de participantes, sin identificar un efecto universal de «sumar 16».

## Definiciones que limitan las conclusiones

- **Detector por puntos:** no resuelve todos los desempates ya decididos. En los datos observados, Jordan y Panama están eliminados por puntos/enfrentamientos directos en los nueve patrones de J3, pero el detector conserva «competitivo». Argentina tiene el primer lugar asegurado por ese razonamiento, aunque el diagnóstico de posición por puntos pueda dejarlo abierto. `observed_h2h_proof.csv` contiene la comprobación. N02 y N03 aplican su desempate final; N04/N05 tienen otro alcance. Por tanto, no se anuncian conteos exactos de todos los incentivos reglamentarios.
- **Colusión:** la oportunidad estricta compara clasificación garantizada contra una alternativa sin garantía, que puede ser incierta. No exige probar eliminación en la alternativa. La robusta exige un mismo resultado propio que satisfaga la condición en los tres resultados posibles del otro partido (existe r, para todo s). No equivale a demostrar un acuerdo real ni una estrategia de equilibrio.
- **Cronología:** se conocen únicamente grupos terminados antes de J3 del grupo evaluado. Los indicadores de dependencia son posibilidades conservadoras; las fracciones de patrones no son probabilidades W/D/L.
- **MCMC:** particiones únicas no prueban mezcla uniforme. El solapamiento medio de parejas entre sorteos es 10,350% / 7,409% / 7,145%. Ningún par de sorteos comparte más de dos grupos completos. Los controles independientes de 5.000 y 20.000 propuestas resultan comparables en estos diagnósticos. Hubo una señal exploratoria en 64-conf (p sin ajuste 0,019; Holm para seis pruebas 0,114). No se presenta el no rechazo como prueba de igualdad ni se elimina artificialmente ningún sorteo válido.
- **Inferencia:** los IC reflejan simulación condicional a ratings, calibración y sampler. No incluyen incertidumbre de parámetros, sesgo por simplificaciones, respuestas conductuales a los incentivos ni todos los posibles diseños de 64.

## Seguimiento pendiente

1. Incorporar al manuscrito las definiciones conservadoras y decidir con la dirección si se necesita un detector exacto de desempates. Si se cambia el estimando, se deberán regenerar y comparar N04/N05; no basta retocar etiquetas.
2. Si se exige demostrar uniformidad del sampler, ampliar la justificación teórica y los diagnósticos; las validaciones empíricas actuales no la prueban.
3. No atribuir optimalidad a R=15. Un objetivo por sorteo o una nueva restricción de costo requiere un diseño específico.
La ejecución estándar de Jupyter en GitHub ya está verificada; no queda pendiente técnico de ejecución para esta versión. Los puntos anteriores son límites de alcance y decisiones metodológicas para el manuscrito.

## Fuentes y trazabilidad

- Csató y Gyimesi, *Increasing competitiveness by imbalanced groups: The example of the 48-team FIFA World Cup*, DOI https://doi.org/10.1016/j.ejor.2025.11.025: modelo de partidos, +100 y ponderación por expectativa Elo. La regla simétrica entre anfitriones y la cronología concreta de esta tesis se declaran como decisiones de aplicación.
- Csató y Petróczy (2025), *Competitive balance in the UEFA Champions League group stage: Novel measures show no evidence of decline*, DOI https://doi.org/10.1007/s10479-025-06780-9: normalización de CB1A. Se utiliza la versión actualizada del artículo.
- Datos congelados y fuentes: `Datos/README_DATOS.md` y `Datos/docs/fuentes_y_trazabilidad.csv`.
- Código y resultados anteriores: historial de Git previo a esta revisión, commit `98ffe2e16ab0aaddfd6dabf0fc3cf386dd2bc742`. No se mezclan con la corrida actual.
