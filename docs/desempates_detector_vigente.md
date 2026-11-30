# Detector mejorado de N04/N05: desempates y resultados vigentes

**Rama:** `analysis/precision-300-draws`. El detector mejorado **ya estaba implementado** antes de esta verificación en `src/detector_estados.py` e integrado por `src/monte_carlo_mejorado.py`. No confundir con el detector histórico basado solamente en puntos (`src/monte_carlo.py` y `Resultados/base_15_detector_puntos/`).

## Qué se comprueba antes de la tercera jornada

- Se conoce J1/J2 de todos los grupos y, en 48 equipos, la J3 de los grupos que terminaron antes según el calendario oficial. Los partidos simultáneos no se anticipan.
- Se enumeran los nueve pares posibles de victoria, empate o derrota de los partidos pendientes del grupo.
- Los goles futuros **no** se fijan en 0, 1, 10 o ningún otro valor. El algoritmo los representa simbólicamente, sin un techo arbitrario, para identificar posiciones que pueden certificarse.
- En los desempates internos se consideran los enfrentamientos directos, su aplicación a subgrupos y, cuando corresponde, diferencia de gol, goles a favor y el desempate final implementado en N02.
- Para los ocho mejores terceros se utilizan los puntos, la diferencia de gol y los goles a favor **ya conocidos** de terceros de grupos finalizados. Los grupos que todavía no terminaron se tratan mediante límites conservadores de puntos basados en J1/J2.
- Si la información es insuficiente para asegurar clasificación o eliminación, la selección se mantiene como competitiva. El algoritmo es conservador: puede incluir posiciones que no sean conjuntamente realizables, por lo que **no** es un solucionador exacto de todos los marcadores futuros ni un estimador de probabilidad de clasificación.

## Prueba de regresión añadida

`tests/test_detector_desempates_terceros.py` verifica dos casos específicos:

1. Un tercero con cuatro puntos y diferencia de gol cero queda por encima o por debajo de otros terceros que también tienen cuatro puntos. Cambiar exclusivamente la diferencia de gol de los terceros conocidos cambia la certificación de clasificación a eliminación.
2. Cuando el mismo equipo todavía puede perder por uno o muchos goles, su diferencia de gol actual no permite fijar el desempate. El detector mantiene el estado incierto.

Estas pruebas complementan `tests/test_detector_mejorado.py`, que ya compara el orden exacto de grupos cerrados con N02, prueba muchos marcadores y verifica que no se adelanten resultados futuros.

## Resultados que deben citarse en la tesis

Estos son los **resultados ya calculados y versionados** de la muestra definitiva (56.000 torneos), no una nueva corrida realizada al agregar las pruebas:

| Escenario | Equipos stakeless | Partidos stakeless | Índice ponderado |
| --- | ---: | ---: | ---: |
| 48-real, 2.000 torneos simulados | 36,94 % | 49,53 % | 0,2009 |
| 48-redraw, 300 sorteos × 60 torneos | 34,69 % | 48,34 % | 0,1945 |
| 64-confederaciones, 300 × 60 | 31,12 % | 44,92 % | 0,1556 |
| 64-Elo, 300 × 60 | 29,07 % | 42,79 % | 0,1467 |

En N05, la tasa de equipos con posible dependencia intergrupal es 50,97 % en 48-redraw; en los escenarios de 64 es cero por construcción. La oportunidad de colusión condicional estricta de partidos es 7,40 % en 48-redraw, 2,59 % en 64-confederaciones y 3,01 % en 64-Elo.

**Fuente de verdad:** `Resultados/actuales/resumen_n04.csv`, `resumen_n05.csv`, `resumen_n06.csv`, `precision.csv` y `manifest.json`. Para aislar el efecto del detector del aumento de repeticiones consultar `efecto_detector_emparejado.csv` y `efecto_ampliacion_emparejado.csv`.

La estimación conservadora basada solo en puntos, usada como referencia histórica, no debe aparecer como resultado principal del manuscrito. N06 no necesita recalcularse al cambiar el criterio de desempates.

## Aclaración para la sección 5.2 del manuscrito

Reemplazar la afirmación «N04 trabaja solo con puntos y no utiliza diferencias de gol futuras» por: «N04 analiza los posibles resultados de los dos partidos restantes y aplica los criterios de desempate que pueden resolverse sin conocer los marcadores futuros. Para ello considera los enfrentamientos directos y las diferencias de gol cuando la información permite obtener una conclusión segura. Si el resultado depende de goles todavía desconocidos o de partidos de otros grupos pendientes, mantiene abierta la clasificación. El procedimiento es conservador, por lo que la ausencia de una certificación no demuestra que exista un marcador futuro efectivamente realizable».

No se modificaron aquí las semillas, los sorteos, el modelo Elo–Poisson ni los resultados numéricos previamente validados.
