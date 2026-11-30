# Detector mejorado y ampliación a 60 torneos por sorteo

## Decisiones y alcance

Se fijaron 60 repeticiones antes de ejecutar la ampliación. Se conservaron los mismos 300 sorteos de cada escenario, las semillas de los primeros 15 torneos y los 2.000 torneos de 48-real. Se añadieron 40.500 torneos: la muestra actual contiene 56.000. No se eligió el tamaño según el resultado final. 60 mejora la precisión deportiva; no es un óptimo demostrado ni garantiza precisión alta para cada sorteo individual.

N04/N05 usan ahora `src/detector_estados.py` y el adaptador `src/monte_carlo_mejorado.py`. El motor por puntos anterior se conserva como referencia para medir el cambio. El detector enumera los nueve resultados conjuntos de J3. Representa los goles futuros mediante expresiones simbólicas sin límite arbitrario de marcador y aplica la secuencia de desempates de N02, incluidos enfrentamientos directos y su reaplicación a subgrupos. Certifica los órdenes que pueden resolverse sin conocer marcadores futuros.

Para los mejores terceros utiliza los resultados completos de grupos ya finalizados y cotas de puntos de los grupos pendientes calculadas con sus J1/J2 conocidas. El fixture congelado deja 17 horas entre el último inicio de J2 y el primero de J3; el código verifica que haya al menos tres horas. Las J3 de grupos posteriores permanecen desconocidas. Un calendario diferente que viole esa separación requiere construir otros cortes informativos.

El detector sigue siendo conservador: las comparaciones simbólicas pueden admitir combinaciones que no sean realizables conjuntamente y las cotas de terceros pendientes no resuelven todos sus desempates futuros. «Competitivo» significa que no se pudo certificar clasificación ni eliminación. No se promete un solucionador exacto de todos los marcadores. Se heredan las reglas de N02, incluido su desempate final por ranking y la omisión de tarjetas.

## Comparación controlada

Primero se volvió a analizar la muestra original con ambos detectores. Se reprodujeron sus 15.500 filas y métricas anteriores usando las mismas semillas. Se verificó equipo por equipo que ninguna certificación anterior se perdiera. Luego se compararon prefijos de 15, 30 y 60 con el detector mejorado. El efecto del detector y el de ampliar la muestra están separados: `efecto_detector_emparejado.csv` y `efecto_ampliacion_emparejado.csv` contienen sus intervalos emparejados.

Las tablas siguientes expresan tasas como proporciones (multiplicar por 100 para porcentajes). En 48-real las tres columnas usan los mismos 2.000 torneos, no 15 o 60 repeticiones.

### tasa_partidos_stakeless

| Escenario | Anterior (15) | Mejorado (15) | Mejorado (60) | Semiancho IC95 actual |
| --- | --- | --- | --- | --- |
| 48-real | 0.420958 | 0.495333 | 0.495333 | 0.002547 |
| 48-redraw | 0.406259 | 0.482583 | 0.483384 | 0.001126 |
| 64-conf | 0.449382 | 0.449382 | 0.449172 | 0.003390 |
| 64-Elo | 0.426035 | 0.426035 | 0.427899 | 0.003450 |

### weighted_stakeless_equipo

| Escenario | Anterior (15) | Mejorado (15) | Mejorado (60) | Semiancho IC95 actual |
| --- | --- | --- | --- | --- |
| 48-real | 0.167619 | 0.200897 | 0.200897 | 0.001450 |
| 48-redraw | 0.162592 | 0.194045 | 0.194462 | 0.000643 |
| 64-conf | 0.155725 | 0.155725 | 0.155552 | 0.001446 |
| 64-Elo | 0.145790 | 0.145790 | 0.146697 | 0.001421 |

### tasa_partidos_colusion_condicional_estricta

| Escenario | Anterior (15) | Mejorado (15) | Mejorado (60) | Semiancho IC95 actual |
| --- | --- | --- | --- | --- |
| 48-real | 0.035917 | 0.059667 | 0.059667 | 0.002249 |
| 48-redraw | 0.044833 | 0.072944 | 0.073991 | 0.001059 |
| 64-conf | 0.009125 | 0.025611 | 0.025937 | 0.000431 |
| 64-Elo | 0.010597 | 0.030660 | 0.030069 | 0.000463 |

### tasa_partidos_colusion_robusta_ex_ante

| Escenario | Anterior (15) | Mejorado (15) | Mejorado (60) | Semiancho IC95 actual |
| --- | --- | --- | --- | --- |
| 48-real | 0.021458 | 0.036354 | 0.036354 | 0.001634 |
| 48-redraw | 0.028565 | 0.044352 | 0.045852 | 0.000851 |
| 64-conf | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 64-Elo | 0.000000 | 0.000000 | 0.000000 | 0.000000 |

### tasa_equipos_dependencia_intergrupal

| Escenario | Anterior (15) | Mejorado (15) | Mejorado (60) | Semiancho IC95 actual |
| --- | --- | --- | --- | --- |
| 48-real | 0.627010 | 0.493646 | 0.493646 | 0.003201 |
| 48-redraw | 0.653106 | 0.509204 | 0.509650 | 0.001670 |
| 64-conf | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 64-Elo | 0.000000 | 0.000000 | 0.000000 | 0.000000 |

## Ampliación: tasa de partidos stakeless y margen, en puntos porcentuales

| escenario | replicas | estimacion | semiancho |
| --- | --- | --- | --- |
| 48_redraw_estructural | 15 | 48.258333 | 0.192722 |
| 64_confederaciones | 15 | 44.938194 | 0.411592 |
| 64_elo_puro | 15 | 42.603472 | 0.420311 |
| 48_redraw_estructural | 30 | 48.396759 | 0.145943 |
| 64_confederaciones | 30 | 44.867361 | 0.362160 |
| 64_elo_puro | 30 | 42.720139 | 0.373134 |
| 48_redraw_estructural | 60 | 48.338426 | 0.112645 |
| 64_confederaciones | 60 | 44.917187 | 0.339018 |
| 64_elo_puro | 60 | 42.789931 | 0.345003 |

## Precisión y diseño estadístico

Los IC95% describen incertidumbre Monte Carlo condicional al modelo, ratings y sampler. El 95% es una convención de cobertura nominal; no se alcanza aumentando simulaciones, lo que se reduce es el ancho. Los objetivos elegidos por el proyecto son semianchos de 0,005 (0,5 puntos porcentuales) para partidos stakeless y 0,003 unidades para el ponderado. No son umbrales universales ni objetivos específicos de todas las métricas N05.

En 48-real se calcula la incertidumbre entre 2.000 torneos independientes. En los escenarios estructurales se promedian primero las 60 repeticiones de cada sorteo y se calcula t entre las 300 medias; los contrastes de formatos usan Welch. Las diferencias entre detectores y tamaños usan comparaciones emparejadas por sorteo. No se tratan los 18.000 torneos como observaciones independientes. Los análisis de prefijos son diagnósticos, no pruebas de equivalencia ni garantías de cobertura secuencial exacta.

| estimando | metrica | objetivo | semiancho | cumple |
| --- | --- | --- | --- | --- |
| 48_grupos_reales | tasa_partidos_stakeless | 0.005000 | 0.002547 | True |
| 48_grupos_reales | weighted_stakeless_equipo | 0.003000 | 0.001450 | True |
| 64_confederaciones - 48_redraw_estructural | tasa_partidos_stakeless | 0.005000 | 0.003570 | True |
| 64_elo_puro - 48_redraw_estructural | tasa_partidos_stakeless | 0.005000 | 0.003627 | True |
| 64_confederaciones - 48_redraw_estructural | weighted_stakeless_equipo | 0.003000 | 0.001581 | True |
| 64_elo_puro - 48_redraw_estructural | weighted_stakeless_equipo | 0.003000 | 0.001558 | True |

La selección histórica de 2.000 y 300 se hizo ampliando tamaños iniciales de 500 y 50×15 para reducir márgenes. No se presentan como mínimos. Las cifras antiguas de precisión no justifican por sí solas el detector nuevo: arriba se recalculan sus objetivos con la muestra actual. La ampliación de 15 a 60 reduce ruido dentro de cada sorteo, pero no añade nuevos armados de grupos. Que 15 parezca poco no prueba invalidez; el contraste de precisión es el respaldo cuantitativo.

## Interpretación y pendientes reales

El cambio de detector aumenta los certificados en 48 y modifica sustancialmente su comparación con 64. Hay que reemplazar la conclusión anterior basada exclusivamente en puntos. En 64, clasificación y eliminación no cambian en la muestra emparejada, aunque sí se resuelven posiciones. En N05 la dependencia intergrupal es exactamente cero en 64 por construcción. Las oportunidades de colusión son condiciones de clasificación, no evidencia de acuerdos reales; la versión robusta mantiene un mismo resultado propio para los tres resultados del otro partido. Las métricas de oportunidad pueden cambiar sin monotonía al mejorar certificados.

N06 conserva exactamente sus datos y resultados: no cambian los sorteos, los participantes ni la fórmula de paridad. La ventaja +100 Elo para exactamente un anfitrión sigue siendo la única especificación.

PENDIENTE metodológico: decidir si la tesis necesita eliminar también la conservaduría restante con un solucionador conjunto exacto. Los controles de diversidad MCMC no prueban uniformidad perfecta. Los IC no incluyen incertidumbre de parámetros ni cambios conductuales por incentivos. No quedan pendientes las corridas de 60 ni la comparación de detectores aquí publicadas.

## Datos observados

En los 72 resultados observados congelados, el detector mejorado identifica 16 equipos stakeless: 11 clasificados y 5 eliminados. La tasa de equipos es 33.333%; la de partidos, 45.833%; y la de fuertemente stakeless, 20.833%. Sustituir las cifras anteriores de 22,92%, 37,5% y 8,33%. Es una descripción de esos datos, no una validación predictiva.

## Validaciones y reproducibilidad

34 pruebas automatizadas: motor anterior como referencia, reproducción de clasificación N02, cobertura de marcadores concretos y extremos por las cotas simbólicas, casos Jordan/Panama/Argentina, cronología sin filtración de J3 futura, adaptación de torneos completos, conservación de certificados y semillas. Los mismos 900 sorteos son válidos y únicos dentro de cada escenario. Se verifican 56.000 semillas únicas, tamaños y ausencia de filas duplicadas; los resultados originales se reproducen antes de comparar.

Comandos: `python -m pytest -q tests`; `python -m scripts.validate_draws`; `python -m scripts.run_refined_analysis`; `python -m scripts.execute_notebooks`; `python -m scripts.verify_current_results`; `python -m scripts.document_refined_results`. En entornos sin sockets, la ejecución de notebooks admite `--in-process`. El informe de ejecución y la verificación final se guardan en `Resultados/actuales`. GitHub Actions ejecuta además Jupyter estándar; consultar el estado del commit correspondiente.
