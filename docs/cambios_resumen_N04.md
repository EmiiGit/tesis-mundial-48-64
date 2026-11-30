# Qué cambiar en el resumen de N04

## Detector (reemplazar el apartado de alcance)

Evaluamos los nueve resultados conjuntos de J3. Usamos puntos y los desempates que ya podamos resolver, incluidos enfrentamientos directos, sin inventar marcadores futuros. Para mejores terceros también usamos los resultados de grupos ya terminados y lo que conocemos de las dos primeras jornadas de los grupos pendientes. No miramos sus resultados futuros de J3. El detector sigue siendo conservador: competitivo significa que no logramos asegurar clasificación ni eliminación, no que hayamos demostrado ambas posibilidades con todas las reglas.

## Diseño (reemplazar 300×15 y su justificación actual)

48-real mantiene 2.000 torneos. 48-redraw, 64-conf y 64-Elo utilizan ahora 300 sorteos × 60 torneos por sorteo: 18.000 por escenario. Mantuvimos los mismos sorteos y los primeros 15 torneos, y añadimos 45 por sorteo. Elegimos 60 antes de ejecutar para reducir la variación deportiva y comparar los resultados con 15 y 30. No afirmamos que 60 sea óptimo. La incertidumbre se calcula entre las 300 medias por sorteo.

## Resultados (reemplazar todas las cifras anteriores)

| Escenario | Equipos S (%) | Clasificados (%) | Eliminados (%) | Partidos S (%) | Ponderado |
| --- | --- | --- | --- | --- | --- |
| 48-real | 36.943750 | 32.898958 | 4.044792 | 49.533333 | 0.200897 |
| 48-redraw | 34.694329 | 29.140162 | 5.554167 | 48.338426 | 0.194462 |
| 64-conf | 31.123438 | 15.566406 | 15.557031 | 44.917187 | 0.155552 |
| 64-Elo | 29.065625 | 14.612587 | 14.453038 | 42.789931 | 0.146697 |

Las cifras anteriores mezclaban una limitación del detector con lo que buscábamos medir: algunos equipos parecían competitivos porque no aprovechábamos información que ya permitía clasificarlos o eliminarlos. Al mejorar el detector aumentan los casos stakeless de 48. Por eso debemos reemplazar también las conclusiones comparativas, usando estas cifras y sus intervalos.

## Objetivos de precisión

Usamos IC95% con margen objetivo máximo de ±0,5 puntos porcentuales para partidos stakeless y ±0,003 para el índice ponderado. En 48-real se evalúan las medias; en los escenarios estructurales, las diferencias de cada formato de 64 respecto de 48-redraw. La nueva corrida cumple los seis controles. Los valores concretos están en el informe de mejora, junto con las comparaciones de detector y de tamaño por separado.

## Referencia observada (reemplazar cifras)

En los 72 resultados observados congelados, el detector mejorado identifica 16 equipos stakeless: 11 clasificados y 5 eliminados. La tasa de equipos es 33.333%; la de partidos, 45.833%; y la de fuertemente stakeless, 20.833%. Sustituir las cifras anteriores de 22,92%, 37,5% y 8,33%. Es una descripción de esos datos, no una validación predictiva.

## Validaciones y reproducibilidad (dejar al final)

Conservamos semillas y sorteos para comparar ambos detectores sobre los mismos torneos. Reprodujimos las métricas originales y verificamos que ninguna clasificación o eliminación antes asegurada se perdiera. Pasaron 34 pruebas, incluidos desempates, cronología y casos concretos. Se verifican los tamaños, las semillas únicas y los sorteos originales. El diseño y los resultados completos quedan guardados en Git. El detector conserva algunas cotas prudentes: un análisis exacto de todas las combinaciones futuras sigue siendo una posible mejora, no una tarea ya completada.
