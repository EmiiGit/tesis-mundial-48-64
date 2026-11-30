# Notebook 06 — Paridad competitiva

Estudiamos cuán equilibrados son los enfrentamientos de la fase de grupos antes de jugar. Comparamos 48-redraw, 64-confederaciones y 64-Elo con los mismos 300 sorteos por escenario ya utilizados en N04/N05. Un valor menor de nuestras dos métricas indica mayor paridad.

N06 no mide incentivos ni resultados deportivos: mide diferencias de fortaleza según los ratings adoptados.

## Qué medimos

La métrica principal es CB1A, adaptada a los Elo efectivos de cada enfrentamiento. Si $g$ es la diferencia absoluta de Elo efectivo, calculamos $W=1/(1+10^{-g/400})$ y el desequilibrio $2W-1$. CB1A es su promedio sobre todos los partidos del grupo y luego sobre todos los grupos. Va de 0 (igualdad) hacia 1 (gran desequilibrio). W es una expectativa Elo, no la probabilidad literal de ganar en 90 minutos.

La formulación procede de Csató y Petróczy (2025), sección 4.1, DOI [10.1007/s10479-025-06780-9](https://doi.org/10.1007/s10479-025-06780-9). Su corrección posterior, DOI [10.1007/s10479-025-06833-z](https://doi.org/10.1007/s10479-025-06833-z), corrige otras tablas y no modifica esta definición.

Canadá, México y Estados Unidos reciben +100 Elo únicamente contra un no anfitrión. Entre anfitriones no se suma ventaja. Nuestra aplicación de CB1A usa ese ajuste por partido.

La segunda métrica principal es el promedio de la diferencia absoluta de Elo **efectivo** entre los rivales, en puntos Elo. Ambas medidas incorporan así las mismas condiciones del modelo. Conservamos `media_gap_elo_base` como indicador secundario de la fortaleza original de las selecciones.

## Por qué 300 sorteos y no 300 × 60 observaciones

Una vez fijados los grupos y los Elo, estas métricas quedan determinadas: cada grupo de cuatro tiene seis enfrentamientos. Repetir 60 veces los marcadores no modifica CB1A ni el gap. Contar esas repeticiones como observaciones nuevas reduciría artificialmente la incertidumbre.

Por eso tenemos 300 observaciones por escenario, 900 en total, y evaluamos 79.200 enfrentamientos. Conservamos los 300 sorteos del diseño compartido, cuya cantidad se había elegido al revisar N04. N06 necesitaba comprobar su propia precisión, no heredar automáticamente los umbrales de stakeless.

## Incertidumbre y revisión de precisión

Calculamos IC95% con t de Student para medias y Welch para diferencias entre escenarios independientes. El 95% es una convención de cobertura, no una probabilidad del 95% de que el valor fijo esté dentro de un intervalo ya observado. Estos intervalos describen error Monte Carlo condicionado al modelo y al muestreo; no incluyen incertidumbre de ratings, calibración ni posible sesgo de mezcla MCMC.

Revisamos los primeros 50, 100, 200 y 300 sorteos de cada escenario. Los prefijos se solapan: son un diagnóstico de estabilidad, no cuatro experimentos independientes ni una prueba de convergencia MCMC.

Para interpretar los resultados de esta auditoría adoptamos **referencias retrospectivas** de semiancho de 0,002 unidades CB1A y 1 punto Elo. No fueron criterios previos para elegir los 300 sorteos. El primero equivale a 0,1 puntos porcentuales en la expectativa Elo media del favorito; el segundo permite informar el gap con error de simulación inferior a un punto Elo. Son tolerancias prácticas, no estándares universales ni diferencias deportivas mínimas demostradas.

Con 200 y con 300 se cumplen las 12 comprobaciones: dos métricas para tres medias y tres diferencias. Conservamos los 300 disponibles por su mayor precisión. No afirmamos que sean el mínimo ni un tamaño óptimo, ni que agregar sorteos deje de aportar información.

## Resultados con 300 sorteos

| escenario | metrica | estimacion | semiancho | ic95_inf | ic95_sup |
| --- | --- | --- | --- | --- | --- |
| 48_redraw_estructural | cba1_elo_efectivo | 0.517785 | 0.001290 | 0.516495 | 0.519076 |
| 48_redraw_estructural | media_gap_elo_efectivo | 231.084815 | 0.492932 | 230.591883 | 231.577747 |
| 64_confederaciones | cba1_elo_efectivo | 0.522973 | 0.000768 | 0.522205 | 0.523741 |
| 64_confederaciones | media_gap_elo_efectivo | 231.035000 | 0.256884 | 230.778116 | 231.291884 |
| 64_elo_puro | cba1_elo_efectivo | 0.475959 | 0.000791 | 0.475168 | 0.476750 |
| 64_elo_puro | media_gap_elo_efectivo | 204.953194 | 0.285235 | 204.667959 | 205.238430 |

## Comparaciones principales

| comparacion | metrica | estimacion | ic95_inf | ic95_sup |
| --- | --- | --- | --- | --- |
| 64_confederaciones - 48_redraw_estructural | cba1_elo_efectivo | 0.005188 | 0.003688 | 0.006687 |
| 64_confederaciones - 48_redraw_estructural | media_gap_elo_efectivo | -0.049815 | -0.604909 | 0.505280 |
| 64_elo_puro - 48_redraw_estructural | cba1_elo_efectivo | -0.041826 | -0.043337 | -0.040315 |
| 64_elo_puro - 48_redraw_estructural | media_gap_elo_efectivo | -26.131620 | -26.700261 | -25.562979 |
| 64_confederaciones - 64_elo_puro | cba1_elo_efectivo | 0.047014 | 0.045913 | 0.048114 |
| 64_confederaciones - 64_elo_puro | media_gap_elo_efectivo | 26.081806 | 25.698715 | 26.464896 |

## Por qué 64-conf da resultados distintos según la métrica

Frente a 48-redraw, 64-conf tiene un CB1A mayor en 0,005188: un pequeño empeoramiento según esta métrica. En cambio, su brecha efectiva es 0,0498 puntos menor, con IC95% de −0,6049 a +0,5053: no podemos distinguir esa diferencia de cero con este análisis. Esto no demuestra equivalencia.

No hay contradicción: CB1A transforma cada diferencia Elo con una función no lineal y acotada. Dos conjuntos de partidos pueden tener un gap promedio parecido y distinta distribución de enfrentamientos equilibrados o muy desiguales; por eso pueden tener CB1A distintos. Ambas métricas principales usan ahora los mismos Elo efectivos: la diferencia entre sus conclusiones proviene de la transformación no lineal y de la distribución de brechas.

Lo comprobamos con una descomposición exacta: la diferencia de CB1A efectivo de +0,005188 se divide en +0,003884 de CB1A calculado sobre Elo base y +0,001304 del ajuste de anfitriones. Por tanto, la diferencia no se explica solamente por la localía. El cálculo sobre Elo base es un diagnóstico algebraico, no un escenario deportivo alternativo.

## Figura 6.2: brechas efectivas por intervalos

Los 79.200 enfrentamientos de los 900 sorteos se agrupan en 0–199, 200–399 y 400 puntos o más de Elo efectivo. Los porcentajes se calculan dentro de cada escenario; cada barra suma el 100%.

| escenario | tramo | n | porcentaje |
| --- | --- | --- | --- |
| 48_redraw_estructural | 0–199 | 9875 | 45.717593 |
| 48_redraw_estructural | 200–399 | 8499 | 39.347222 |
| 48_redraw_estructural | 400 o más | 3226 | 14.935185 |
| 64_confederaciones | 0–199 | 13198 | 45.826389 |
| 64_confederaciones | 200–399 | 11696 | 40.611111 |
| 64_confederaciones | 400 o más | 3906 | 13.562500 |
| 64_elo_puro | 0–199 | 15394 | 53.451389 |
| 64_elo_puro | 200–399 | 10519 | 36.524306 |
| 64_elo_puro | 400 o más | 2887 | 10.024306 |

## Conclusión e hipótesis de la tesis

64-Elo mejora claramente ambas métricas frente a 48-redraw: CB1A disminuye 0,041826 y el gap promedio baja 26,132 puntos Elo. 64-conf presenta un empeoramiento pequeño en CB1A y no una diferencia concluyente en la brecha efectiva.

Estos resultados no respaldan que ampliar de 48 a 64 selecciones empeore necesariamente la paridad. Bajo nuestros participantes, ratings y reglas de sorteo, el resultado depende del escenario de selección y armado de grupos. La comparación entre los dos escenarios de 64 refuerza esa importancia, pero no identifica por sí sola el efecto causal aislado de cada regla.

La paridad de N06 es previa al juego. No demuestra cómo serán los marcadores reales ni cómo cambiará el esfuerzo de los equipos.

## Validaciones, reproducibilidad y alcance del cierre

Se verificaron los 900 sorteos completos, comparando el módulo detallado, el cálculo canónico y una referencia independiente basada en la identidad tanh(log(10) × gap / 800). También se contrastó cada enfrentamiento, el promedio por grupos y la descomposición del ajuste de anfitriones. Las diferencias fueron únicamente redondeos numéricos menores que 10⁻¹². CB1A y la brecha base histórica se preservan; la brecha efectiva pasa a ser principal. Los resultados de N04 y N05 no cambian.

Los sorteos provienen del diseño previamente validado: 300 válidos y distintos por escenario. La unicidad no demuestra por sí sola uniformidad o independencia perfecta; se mantiene el alcance de la auditoría MCMC de N03.

Para reproducir: `python -m scripts.audit_n06 --solo-elo`, `python -m scripts.document_n06_audit` y `python -m pytest -q tests/test_auditoria_n06.py tests/test_actualizacion_n06.py`. Los archivos en `Resultados/auditoria_n06/` guardan validaciones por sorteo, prefijos, diferencias, distribución de gaps, descomposición y hashes de entradas.

No se detectaron errores de cálculo que requieran nuevas simulaciones. Ampliar la muestra para diferencias más pequeñas o estudiar incertidumbre de ratings queda como extensión opcional, no como tarea necesaria para estos resultados. La validación remota del nuevo commit debe consultarse en GitHub Actions; no se presume aprobada por estas comprobaciones locales.

## Auditoría de prefijos completa

| tipo | escenario | comparacion | sorteos | metrica | estimacion | semiancho | objetivo | cumple |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| media | 48_redraw_estructural |  | 50 | cba1_elo_efectivo | 0.515512 | 0.003287 | 0.002000 | False |
| media | 48_redraw_estructural |  | 50 | media_gap_elo_efectivo | 230.236667 | 1.253989 | 1.000000 | False |
| media | 64_confederaciones |  | 50 | cba1_elo_efectivo | 0.522032 | 0.001842 | 0.002000 | True |
| media | 64_confederaciones |  | 50 | media_gap_elo_efectivo | 230.760417 | 0.680948 | 1.000000 | True |
| media | 64_elo_puro |  | 50 | cba1_elo_efectivo | 0.475576 | 0.001994 | 0.002000 | True |
| media | 64_elo_puro |  | 50 | media_gap_elo_efectivo | 204.978750 | 0.697309 | 1.000000 | True |
| media | 48_redraw_estructural |  | 100 | cba1_elo_efectivo | 0.517664 | 0.002246 | 0.002000 | False |
| media | 48_redraw_estructural |  | 100 | media_gap_elo_efectivo | 230.961944 | 0.866618 | 1.000000 | True |
| media | 64_confederaciones |  | 100 | cba1_elo_efectivo | 0.522624 | 0.001320 | 0.002000 | True |
| media | 64_confederaciones |  | 100 | media_gap_elo_efectivo | 230.996250 | 0.476964 | 1.000000 | True |
| media | 64_elo_puro |  | 100 | cba1_elo_efectivo | 0.476129 | 0.001364 | 0.002000 | True |
| media | 64_elo_puro |  | 100 | media_gap_elo_efectivo | 205.087083 | 0.505242 | 1.000000 | True |
| media | 48_redraw_estructural |  | 200 | cba1_elo_efectivo | 0.518078 | 0.001601 | 0.002000 | True |
| media | 48_redraw_estructural |  | 200 | media_gap_elo_efectivo | 231.072083 | 0.603804 | 1.000000 | True |
| media | 64_confederaciones |  | 200 | cba1_elo_efectivo | 0.523402 | 0.000953 | 0.002000 | True |
| media | 64_confederaciones |  | 200 | media_gap_elo_efectivo | 231.185417 | 0.321024 | 1.000000 | True |
| media | 64_elo_puro |  | 200 | cba1_elo_efectivo | 0.475875 | 0.000969 | 0.002000 | True |
| media | 64_elo_puro |  | 200 | media_gap_elo_efectivo | 204.967292 | 0.359883 | 1.000000 | True |
| media | 48_redraw_estructural |  | 300 | cba1_elo_efectivo | 0.517785 | 0.001290 | 0.002000 | True |
| media | 48_redraw_estructural |  | 300 | media_gap_elo_efectivo | 231.084815 | 0.492932 | 1.000000 | True |
| media | 64_confederaciones |  | 300 | cba1_elo_efectivo | 0.522973 | 0.000768 | 0.002000 | True |
| media | 64_confederaciones |  | 300 | media_gap_elo_efectivo | 231.035000 | 0.256884 | 1.000000 | True |
| media | 64_elo_puro |  | 300 | cba1_elo_efectivo | 0.475959 | 0.000791 | 0.002000 | True |
| media | 64_elo_puro |  | 300 | media_gap_elo_efectivo | 204.953194 | 0.285235 | 1.000000 | True |
| diferencia |  | 64_confederaciones - 48_redraw_estructural | 50 | cba1_elo_efectivo | 0.006520 | 0.003733 | 0.002000 | False |
| diferencia |  | 64_confederaciones - 48_redraw_estructural | 50 | media_gap_elo_efectivo | 0.523750 | 1.414360 | 1.000000 | False |
| diferencia |  | 64_elo_puro - 48_redraw_estructural | 50 | cba1_elo_efectivo | -0.039936 | 0.003807 | 0.002000 | False |
| diferencia |  | 64_elo_puro - 48_redraw_estructural | 50 | media_gap_elo_efectivo | -25.257917 | 1.421847 | 1.000000 | False |
| diferencia |  | 64_confederaciones - 64_elo_puro | 50 | cba1_elo_efectivo | 0.046456 | 0.002681 | 0.002000 | False |
| diferencia |  | 64_confederaciones - 64_elo_puro | 50 | media_gap_elo_efectivo | 25.781667 | 0.962473 | 1.000000 | True |
| diferencia |  | 64_confederaciones - 48_redraw_estructural | 100 | cba1_elo_efectivo | 0.004960 | 0.002593 | 0.002000 | False |
| diferencia |  | 64_confederaciones - 48_redraw_estructural | 100 | media_gap_elo_efectivo | 0.034306 | 0.984854 | 1.000000 | True |
| diferencia |  | 64_elo_puro - 48_redraw_estructural | 100 | cba1_elo_efectivo | -0.041535 | 0.002615 | 0.002000 | False |
| diferencia |  | 64_elo_puro - 48_redraw_estructural | 100 | media_gap_elo_efectivo | -25.874861 | 0.998465 | 1.000000 | True |
| diferencia |  | 64_confederaciones - 64_elo_puro | 100 | cba1_elo_efectivo | 0.046495 | 0.001886 | 0.002000 | True |
| diferencia |  | 64_confederaciones - 64_elo_puro | 100 | media_gap_elo_efectivo | 25.909167 | 0.690554 | 1.000000 | True |
| diferencia |  | 64_confederaciones - 48_redraw_estructural | 200 | cba1_elo_efectivo | 0.005324 | 0.001859 | 0.002000 | True |
| diferencia |  | 64_confederaciones - 48_redraw_estructural | 200 | media_gap_elo_efectivo | 0.113333 | 0.682404 | 1.000000 | True |
| diferencia |  | 64_elo_puro - 48_redraw_estructural | 200 | cba1_elo_efectivo | -0.042203 | 0.001867 | 0.002000 | True |
| diferencia |  | 64_elo_puro - 48_redraw_estructural | 200 | media_gap_elo_efectivo | -26.104792 | 0.701259 | 1.000000 | True |
| diferencia |  | 64_confederaciones - 64_elo_puro | 200 | cba1_elo_efectivo | 0.047528 | 0.001355 | 0.002000 | True |
| diferencia |  | 64_confederaciones - 64_elo_puro | 200 | media_gap_elo_efectivo | 26.218125 | 0.480806 | 1.000000 | True |
| diferencia |  | 64_confederaciones - 48_redraw_estructural | 300 | cba1_elo_efectivo | 0.005188 | 0.001499 | 0.002000 | True |
| diferencia |  | 64_confederaciones - 48_redraw_estructural | 300 | media_gap_elo_efectivo | -0.049815 | 0.555094 | 1.000000 | True |
| diferencia |  | 64_elo_puro - 48_redraw_estructural | 300 | cba1_elo_efectivo | -0.041826 | 0.001511 | 0.002000 | True |
| diferencia |  | 64_elo_puro - 48_redraw_estructural | 300 | media_gap_elo_efectivo | -26.131620 | 0.568641 | 1.000000 | True |
| diferencia |  | 64_confederaciones - 64_elo_puro | 300 | cba1_elo_efectivo | 0.047014 | 0.001100 | 0.002000 | True |
| diferencia |  | 64_confederaciones - 64_elo_puro | 300 | media_gap_elo_efectivo | 26.081806 | 0.383090 | 1.000000 | True |
