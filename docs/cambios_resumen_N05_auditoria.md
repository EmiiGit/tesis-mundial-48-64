# Cambios para los resúmenes de Google Docs

## N04: agregar al diseño y a validaciones
La auditoría conjunta examinó 50, 100, 200 y 300 sorteos con 15, 30 y 60 torneos por sorteo, utilizando las corridas existentes. Los seis objetivos de precisión de N04 siguen cumpliéndose. Conservamos 300×60 y 2.000 torneos 48-real como diseños suficientes, no como tamaños mínimos u óptimos demostrados. No se generaron torneos adicionales ni cambiaron los resultados de stakeless.

## N05: reemplazar el pendiente de convergencia
Se completó una auditoría específica de estabilidad y precisión. Adoptamos retrospectivamente un margen máximo de ±0,5 puntos porcentuales para las tasas y diferencias de N05, y revisamos además que el margen de las oportunidades de colusión no nulas no superara el 10% de su valor absoluto. Todas las estimaciones no nulas evaluadas cumplen estas referencias. El mayor margen de las medias es ±0,403 pp; entre las diferencias estructurales, ±0,197 pp. Se mantienen 2.000 torneos en 48-real y 300×60 en los escenarios estructurales. La estabilidad no implica que los números dejen de cambiar; más simulaciones podrían mejorar la precisión, pero no son necesarias para estas referencias.

En 48-real, 1.000 torneos alcanzaban los objetivos N04 pero no la referencia de todas las métricas N05: el mayor margen era ±0,574 pp. Con 2.000 es ±0,403 pp. Esta auditoría respalda conservar la muestra completa.

## N05: aclarar los resultados de dependencia
Usar el título **Equipos/partidos con posible dependencia intergrupal según el detector**. El 50,97% en 48-redraw significa que aproximadamente la mitad presenta al menos un escenario marcado. No significa que la mitad termine tercero ni que efectivamente dependa de resultados ajenos. Varios equipos del mismo grupo pueden cumplirlo en escenarios distintos.

Una muestra diagnóstica de 12 torneos existentes incluyó 576 equipos, de los cuales el detector marcó 282. Para 274 se construyeron ejemplos concretos donde, manteniendo fijo el marcador de su grupo, cambiar únicamente los resultados pendientes de otros grupos cambia su clasificación. Los ejemplos pueden incluir marcadores extremos: prueban posibilidad, no probabilidad.

**Limitación documentada:** ocho casos quedaron sin testigo en la grilla examinada. No sabemos por esta búsqueda si son posibilidades reales o sobreaproximaciones. La muestra no permite estimar un porcentaje global de falsos positivos. Se conserva el resultado como indicador conservador. Resolver exactamente esos casos y medir la sobreaproximación global queda como extensión si se desea una tasa de dependencia realizable exacta.

## N05: reemplazar la explicación del cero robusto en 64
La oportunidad robusta estricta es imposible en el formato de 64 bajo nuestra definición: grupos de cuatro, dos clasificados, puntos 3/1/0 y el mismo resultado W/D/L protector para ambos participantes ante cualquiera de los tres desenlaces del otro partido.

Si ese resultado es una victoria, el perdedor ya garantizado también queda garantizado si empata o gana, por lo que no tiene una alternativa que le quite la garantía. Si es un empate, para proteger a ambos bajo cualquier desenlace externo deben llegar con suficiente ventaja; cuando el otro partido empata, ambos clasifican incluso perdiendo el propio. En ambos casos falla la condición estricta.

La conclusión se apoya en una demostración por puntos y un chequeo exhaustivo de condiciones necesarias, no en la ausencia de casos entre las simulaciones. No significa que toda colusión sea imposible: sí aparecen oportunidades condicionales. En 48 también aparecen oportunidades robustas.

## N05: agregar la procedencia metodológica
La medida de posible dependencia intergrupal es una definición operativa adoptada para esta tesis. Su motivación se vincula con la asimetría informativa de los mejores terceros discutida por Chater et al. (2021). No atribuimos nuestra fórmula literalmente a esos autores ni afirmamos que sea inédita en toda la literatura. Las definiciones condicional y robusta también deben explicitarse como las usadas en este trabajo: detectan oportunidades bajo las reglas, no acuerdos reales ni equilibrios estratégicos demostrados.

## Qué permanece igual
No cambian los porcentajes de las tablas, las semillas, el modelo de anfitriones, el detector ni las simulaciones canónicas. Cambian el respaldo de precisión, la interpretación del cero en 64 y la explicitación de límites. N01–N03 y N06 no se modifican.
