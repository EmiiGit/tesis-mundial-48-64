# Datos de tesis - Mundial FIFA 2026 (paquete final para empezar a programar)

Fecha de armado: 2026-08-31

Este paquete separa fuentes originales (`raw/`), datos listos para Python (`processed/`), configuraciones (`config/`) y documentación (`docs/`).

## Decisiones ya incorporadas

- Fortaleza de equipos: Elo congelado al **10/06/2026**, antes del Mundial.
- El Elo no se actualiza dentro de las simulaciones salvo que más adelante se decida explícitamente lo contrario.
- Desempates: se implementan reglas FIFA relevantes, pero **NO se modelan tarjetas/conducta disciplinaria**. Tras goles, se pasa al FIFA Ranking del 11/06/2026.
- Formato 48: además del caso real, se permiten redraws estructurales de los mismos 48 participantes respetando bombos, anfitriones, restricciones confederativas/play-offs, pathways y patrón oficial de slots.
- Formato 64: 16 grupos de 4, clasifican 2 por grupo, sin mejores terceros. Es contrafactual, no una regla FIFA.
- Comparaciones estructurales: múltiples sorteos + múltiples torneos por sorteo en ambos formatos. Los sorteos se generan con una cadena MCMC de objetivo uniforme sobre asignaciones válidas; el sorteo es la unidad independiente para SE/IC.

## Archivos principales para programar

- `processed/equipos_master_tesis.csv`: los 48 equipos con confederación, grupo, bombo, Elo y FIFA Ranking.
- `processed/partidos_fase_grupos_mundial_2026.csv`: 72 partidos con resultados, sedes y tiempo ET/UTC/local.
- `processed/elo_pre_mundial_2026-06-10.csv`: 242 ratings Elo.
- `processed/fifa_ranking_desempate_2026-06-11.csv`: 211 posiciones FIFA.
- `processed/bombos_sorteo_real_mundial_2026.csv`: bombos oficiales.
- `processed/cupos_confederaciones_mundial_2026.csv`: cupos reales por confederación.
- `processed/combinaciones_495_mejores_terceros_fifa_2026.csv`: Anexo C completo.
- `processed/candidatos_no_clasificados_ordenados_por_elo_2026-06-10.csv`: candidatos ordenados para escenarios de expansión.
- `processed/top16_no_clasificados_por_elo_2026-06-10.csv`: escenario de sensibilidad por mérito Elo.
- `config/reglas_formato_48_tesis.yaml` y `config/reglas_formato_64_contrafactual.yaml`: configuraciones de simulación.

## Decisiones metodológicas ya fijadas

1. Escenario base de 64: los 16 cupos adicionales se reparten proporcionalmente a los 46 cupos directos FIFA 2026 mediante restos mayores (Hamilton); dentro de cada confederación se eligen los mejores no clasificados por Elo.
2. Sensibilidad de composición 64: top-16 global de no clasificados por Elo.
3. Sorteos estructurales 48/64: objetivo uniforme sobre asignaciones válidas mediante MCMC simétrico (5000 pasos por sorteo en la implementación actual), con restricciones propias de cada formato y seeds reproducibles.
4. Redraw 48: mismos 48 clasificados, bombos reales, anfitriones A1/B1/D1, restricciones oficiales relevantes y patrón de slots FIFA 2026.
5. Ventaja de anfitrión: implementación base de +100 Elo para Canadá, México y USA, siguiendo la metodología adoptada en Csató–Gyimesi; puede auditarse como sensibilidad en las corridas finales.

Los tamaños definitivos de Monte Carlo se fijarán por convergencia y precisión, no por un número arbitrario de repeticiones.

## Nota sobre la lista de no clasificados

La página FIFA de eliminados presenta una inconsistencia interna de conteo/listado. El archivo conserva 158 filas extraídas y marca explícitamente dos casos con `SOURCE_PAGE_INCONSISTENCY`. No se corrigió silenciosamente la fuente. La lista top-16 por Elo no depende de esos dos casos.
