# Diversidad de sorteos y controles MCMC

La muestra principal tiene 300 sorteos por escenario, regenerados y validados en `../actuales/validacion_900_sorteos.csv`. `summary.csv` compara particiones exactas, con grupos sin orden interno y sin etiquetas de grupo; también mide grupos completos compartidos y solapamiento de parejas.

Los 128 controles independientes por escenario usan 5.000 y 20.000 propuestas con semillas emparejadas entre longitudes. Las seis comparaciones globales de frecuencias de parejas se evalúan mediante 999 permutaciones y ajuste Holm. Una señal sin ajustar en 64-conf (p=0,019) queda en 0,114 con Holm: no prueba un sesgo ni demuestra igualdad. La uniformidad finita no está probada.

`python -m scripts.audit_draw_diversity` recalcula los diagnósticos desde los grupos completos publicados. `design.json` conserva el diseño previo de generación y su estado histórico; la finalización de torneos se certifica ahora en `Resultados/actuales/`, no en ese documento histórico. No se elimina ni reemplaza ningún sorteo por parecerse a otro.
