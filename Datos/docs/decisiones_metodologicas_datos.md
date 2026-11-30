# Decisiones metodológicas incorporadas al paquete de datos

## Elo
Se usa el snapshot del 10/06/2026 como fortaleza pre-torneo. No se usa Elo de agosto, porque incorporaría información generada por el propio Mundial.

## Tarjetas / conducta
Por decisión de la tesis, no se modelan tarjetas. FIFA sí incluye conducta disciplinaria en su regla oficial de desempate; la implementación de la tesis omite ese criterio y pasa directamente al FIFA Ranking. Esta simplificación debe mencionarse en metodología.

## Ranking FIFA
La tabla del 11/06/2026 se usa únicamente como desempate, no como medida principal de fortaleza. Las 211 posiciones son únicas, por lo que el dataset actual ofrece un orden determinista.

## Formato 64
La estructura 16x4 y top-2 está fijada para la tesis. La distribución de los 16 equipos extra por confederación y el procedimiento exacto de sorteo son decisiones metodológicas aún abiertas.
