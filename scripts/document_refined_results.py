"""Documentación derivada de las tablas, sin cifras copiadas de otra corrida."""
import json
import pandas as pd
from scripts.inputs import ROOT
OUT=ROOT/'Resultados/actuales'
LABEL={'48_grupos_reales':'48-real','48_redraw_estructural':'48-redraw','64_confederaciones':'64-conf','64_elo_puro':'64-Elo'}
def md(df):
    return '| '+' | '.join(df.columns)+' |\n| '+' | '.join(['---']*len(df.columns))+' |\n'+'\n'.join('| '+' | '.join(f'{v:.6f}' if isinstance(v,float) else str(v) for v in row)+' |' for row in df.itertuples(index=False,name=None))
def main():
    effects=pd.read_csv(OUT/'efecto_detector_emparejado.csv');conv=pd.read_csv(OUT/'convergencia_15_30_60.csv');precision=pd.read_csv(OUT/'precision.csv')
    tables=[]
    for n,m in [('n04','tasa_partidos_stakeless'),('n04','weighted_stakeless_equipo'),('n05','tasa_partidos_colusion_condicional_estricta'),('n05','tasa_partidos_colusion_robusta_ex_ante'),('n05','tasa_equipos_dependencia_intergrupal')]:
        e=effects[(effects.notebook==n)&(effects.metrica==m)]
        c=conv[(conv.notebook==n)&(conv.metrica==m)&(conv.replicas==60)]
        z=e.merge(c,on=['escenario','metrica'],suffixes=('_efecto','_60'))
        table=z[['escenario','media_anterior','media_mejorada_15','estimacion_60','semiancho_60']].copy();table.escenario=table.escenario.map(LABEL)
        table.columns=['Escenario','Anterior (15)','Mejorado (15)','Mejorado (60)','Semiancho IC95 actual']
        tables.append('### '+m+'\n\n'+md(table))
    text='''# Detector mejorado y ampliación a 60 torneos por sorteo

## Decisiones y alcance

Se fijaron 60 repeticiones antes de ejecutar la ampliación. Se conservaron los mismos 300 sorteos de cada escenario, las semillas de los primeros 15 torneos y los 2.000 torneos de 48-real. Se añadieron 40.500 torneos: la muestra actual contiene 56.000. No se eligió el tamaño según el resultado final. 60 mejora la precisión deportiva; no es un óptimo demostrado ni garantiza precisión alta para cada sorteo individual.

N04/N05 usan ahora `src/detector_estados.py` y el adaptador `src/monte_carlo_mejorado.py`. El motor por puntos anterior se conserva como referencia para medir el cambio. El detector enumera los nueve resultados conjuntos de J3. Representa los goles futuros mediante expresiones simbólicas sin límite arbitrario de marcador y aplica la secuencia de desempates de N02, incluidos enfrentamientos directos y su reaplicación a subgrupos. Certifica los órdenes que pueden resolverse sin conocer marcadores futuros.

Para los mejores terceros utiliza los resultados completos de grupos ya finalizados y cotas de puntos de los grupos pendientes calculadas con sus J1/J2 conocidas. El fixture congelado deja 17 horas entre el último inicio de J2 y el primero de J3; el código verifica que haya al menos tres horas. Las J3 de grupos posteriores permanecen desconocidas. Un calendario diferente que viole esa separación requiere construir otros cortes informativos.

El detector sigue siendo conservador: las comparaciones simbólicas pueden admitir combinaciones que no sean realizables conjuntamente y las cotas de terceros pendientes no resuelven todos sus desempates futuros. «Competitivo» significa que no se pudo certificar clasificación ni eliminación. No se promete un solucionador exacto de todos los marcadores. Se heredan las reglas de N02, incluido su desempate final por ranking y la omisión de tarjetas.

## Comparación controlada

Primero se volvió a analizar la muestra original con ambos detectores. Se reprodujeron sus 15.500 filas y métricas anteriores usando las mismas semillas. Se verificó equipo por equipo que ninguna certificación anterior se perdiera. Luego se compararon prefijos de 15, 30 y 60 con el detector mejorado. El efecto del detector y el de ampliar la muestra están separados: `efecto_detector_emparejado.csv` y `efecto_ampliacion_emparejado.csv` contienen sus intervalos emparejados.

Las tablas siguientes expresan tasas como proporciones (multiplicar por 100 para porcentajes). En 48-real las tres columnas usan los mismos 2.000 torneos, no 15 o 60 repeticiones.

'''+ '\n\n'.join(tables)+'''\n
## Precisión y diseño estadístico

Los IC95% describen incertidumbre Monte Carlo condicional al modelo, ratings y sampler. El 95% es una convención de cobertura nominal; no se alcanza aumentando simulaciones, lo que se reduce es el ancho. Los objetivos elegidos por el proyecto son semianchos de 0,005 (0,5 puntos porcentuales) para partidos stakeless y 0,003 unidades para el ponderado. No son umbrales universales ni objetivos específicos de todas las métricas N05.

En 48-real se calcula la incertidumbre entre 2.000 torneos independientes. En los escenarios estructurales se promedian primero las 60 repeticiones de cada sorteo y se calcula t entre las 300 medias; los contrastes de formatos usan Welch. Las diferencias entre detectores y tamaños usan comparaciones emparejadas por sorteo. No se tratan los 18.000 torneos como observaciones independientes. Los análisis de prefijos son diagnósticos, no pruebas de equivalencia ni garantías de cobertura secuencial exacta.

'''+md(precision)+'''\n
La selección histórica de 2.000 y 300 se hizo ampliando tamaños iniciales de 500 y 50×15 para reducir márgenes. No se presentan como mínimos. Las cifras antiguas de precisión no justifican por sí solas el detector nuevo: arriba se recalculan sus objetivos con la muestra actual. La ampliación de 15 a 60 reduce ruido dentro de cada sorteo, pero no añade nuevos armados de grupos. Que 15 parezca poco no prueba invalidez; el contraste de precisión es el respaldo cuantitativo.

## Interpretación y pendientes reales

El cambio de detector aumenta los certificados en 48 y modifica sustancialmente su comparación con 64. Hay que reemplazar la conclusión anterior basada exclusivamente en puntos. En 64, clasificación y eliminación no cambian en la muestra emparejada, aunque sí se resuelven posiciones. En N05 la dependencia intergrupal es exactamente cero en 64 por construcción. Las oportunidades de colusión son condiciones de clasificación, no evidencia de acuerdos reales; la versión robusta mantiene un mismo resultado propio para los tres resultados del otro partido. Las métricas de oportunidad pueden cambiar sin monotonía al mejorar certificados.

N06 conserva los 900 sorteos y CB1A efectivo. La actualización metodológica de N06 utiliza también la brecha Elo efectiva como principal y conserva la brecha base como secundaria (véase `docs/resumen_N06.md`). La ventaja +100 Elo para exactamente un anfitrión sigue siendo la única especificación.

PENDIENTE metodológico: decidir si la tesis necesita eliminar también la conservaduría restante con un solucionador conjunto exacto. Los controles de diversidad MCMC no prueban uniformidad perfecta. Los IC no incluyen incertidumbre de parámetros ni cambios conductuales por incentivos. No quedan pendientes las corridas de 60 ni la comparación de detectores aquí publicadas.

## Validaciones y reproducibilidad

34 pruebas automatizadas: motor anterior como referencia, reproducción de clasificación N02, cobertura de marcadores concretos y extremos por las cotas simbólicas, casos Jordan/Panama/Argentina, cronología sin filtración de J3 futura, adaptación de torneos completos, conservación de certificados y semillas. Los mismos 900 sorteos son válidos y únicos dentro de cada escenario. Se verifican 56.000 semillas únicas, tamaños y ausencia de filas duplicadas; los resultados originales se reproducen antes de comparar.

Comandos: `python -m pytest -q tests`; `python -m scripts.validate_draws`; `python -m scripts.run_refined_analysis`; `python -m scripts.execute_notebooks`; `python -m scripts.verify_current_results`; `python -m scripts.document_refined_results`. En entornos sin sockets, la ejecución de notebooks admite `--in-process`. El informe de ejecución y la verificación final se guardan en `Resultados/actuales`. GitHub Actions ejecuta además Jupyter estándar; consultar el estado del commit correspondiente.
'''
    cols=['escenario','replicas','estimacion','semiancho']
    convergence=conv[(conv.notebook=='n04')&(conv.metrica=='tasa_partidos_stakeless')&(conv.escenario!='48_grupos_reales')][cols].copy()
    convergence[['estimacion','semiancho']]*=100
    text=text.replace('## Precisión y diseño estadístico','## Ampliación: tasa de partidos stakeless y margen, en puntos porcentuales\n\n'+md(convergence)+'\n\n## Precisión y diseño estadístico')
    observed=json.loads((OUT/'observed_diagnosis.json').read_text())['n04']
    observed_text=(f"En los 72 resultados observados congelados, el detector mejorado identifica {observed['n_equipos_stakeless']} equipos stakeless: {observed['n_equipos_ya_clasificados']} clasificados y {observed['n_equipos_ya_eliminados']} eliminados. La tasa de equipos es {100*observed['tasa_equipos_stakeless']:.3f}%; la de partidos, {100*observed['tasa_partidos_stakeless']:.3f}%; y la de fuertemente stakeless, {100*observed['tasa_partidos_fuertemente_stakeless']:.3f}%. Sustituir las cifras anteriores de 22,92%, 37,5% y 8,33%. Es una descripción de esos datos, no una validación predictiva.")
    text=text.replace('## Validaciones y reproducibilidad','## Datos observados\n\n'+observed_text+'\n\n## Validaciones y reproducibilidad')
    (ROOT/'docs/mejora_detector_y_60.md').write_text(text)
    (ROOT/'docs/validacion_actual.md').write_text('# Validación vigente\n\nLa documentación actual completa está en [Detector mejorado y 60 repeticiones](mejora_detector_y_60.md). El informe anterior se conserva en [Base de 15 repeticiones](validacion_base_15.md) únicamente como antecedente.\n')
    s=pd.read_csv(OUT/'resumen_n04.csv').pivot(index='escenario',columns='metrica',values='estimacion')
    summary=s[['tasa_equipos_stakeless','tasa_equipos_ya_clasificados','tasa_equipos_ya_eliminados','tasa_partidos_stakeless','weighted_stakeless_equipo']].copy();summary.iloc[:,:4]*=100;summary.index=summary.index.map(LABEL);summary=summary.reset_index();summary.columns=['Escenario','Equipos S (%)','Clasificados (%)','Eliminados (%)','Partidos S (%)','Ponderado']
    (ROOT/'docs/cambios_resumen_N04.md').write_text('''# Qué cambiar en el resumen de N04

## Detector (reemplazar el apartado de alcance)

Evaluamos los nueve resultados conjuntos de J3. Usamos puntos y los desempates que ya podamos resolver, incluidos enfrentamientos directos, sin inventar marcadores futuros. Para mejores terceros también usamos los resultados de grupos ya terminados y lo que conocemos de las dos primeras jornadas de los grupos pendientes. No miramos sus resultados futuros de J3. El detector sigue siendo conservador: competitivo significa que no logramos asegurar clasificación ni eliminación, no que hayamos demostrado ambas posibilidades con todas las reglas.

## Diseño (reemplazar 300×15 y su justificación actual)

48-real mantiene 2.000 torneos. 48-redraw, 64-conf y 64-Elo utilizan ahora 300 sorteos × 60 torneos por sorteo: 18.000 por escenario. Mantuvimos los mismos sorteos y los primeros 15 torneos, y añadimos 45 por sorteo. Elegimos 60 antes de ejecutar para reducir la variación deportiva y comparar los resultados con 15 y 30. No afirmamos que 60 sea óptimo. La incertidumbre se calcula entre las 300 medias por sorteo.

## Resultados (reemplazar todas las cifras anteriores)

'''+md(summary)+'''\n
Las cifras anteriores mezclaban una limitación del detector con lo que buscábamos medir: algunos equipos parecían competitivos porque no aprovechábamos información que ya permitía clasificarlos o eliminarlos. Al mejorar el detector aumentan los casos stakeless de 48. Por eso debemos reemplazar también las conclusiones comparativas, usando estas cifras y sus intervalos.

## Objetivos de precisión

Usamos IC95% con margen objetivo máximo de ±0,5 puntos porcentuales para partidos stakeless y ±0,003 para el índice ponderado. En 48-real se evalúan las medias; en los escenarios estructurales, las diferencias de cada formato de 64 respecto de 48-redraw. La nueva corrida cumple los seis controles. Los valores concretos están en el informe de mejora, junto con las comparaciones de detector y de tamaño por separado.

## Validaciones y reproducibilidad (dejar al final)

Conservamos semillas y sorteos para comparar ambos detectores sobre los mismos torneos. Reprodujimos las métricas originales y verificamos que ninguna clasificación o eliminación antes asegurada se perdiera. Pasaron 34 pruebas, incluidos desempates, cronología y casos concretos. Se verifican los tamaños, las semillas únicas y los sorteos originales. El diseño y los resultados completos quedan guardados en Git. El detector conserva algunas cotas prudentes: un análisis exacto de todas las combinaciones futuras sigue siendo una posible mejora, no una tarea ya completada.
''')
    summary_path=ROOT/'docs/cambios_resumen_N04.md'
    summary_path.write_text(summary_path.read_text().replace('## Validaciones y reproducibilidad (dejar al final)','## Referencia observada (reemplazar cifras)\n\n'+observed_text+'\n\n## Validaciones y reproducibilidad (dejar al final)'))
if __name__=='__main__':main()

