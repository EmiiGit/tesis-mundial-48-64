"""Documenta la auditoría N06 con Elo efectivos en ambas métricas principales."""
import json
import pandas as pd
import nbformat as nb
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scripts.inputs import ROOT
from scripts.audit_n06 import OUT

def table(df):
    cols=list(df.columns)
    def val(v):return f'{v:.6f}' if isinstance(v,float) else str(v)
    return '| '+' | '.join(cols)+' |\n| '+' | '.join(['---']*len(cols))+' |\n'+'\n'.join('| '+' | '.join(val(v) for v in row)+' |' for row in df.itertuples(index=False,name=None))

def main():
    means=pd.read_csv(OUT/'medias_prefijos.csv');diffs=pd.read_csv(OUT/'diferencias_prefijos.csv');checks=pd.read_csv(OUT/'precision.csv')
    primary=['cba1_elo_efectivo','media_gap_elo_efectivo']
    sections=[('Notebook 06 — Paridad competitiva', '''Estudiamos cuán equilibrados son los enfrentamientos de la fase de grupos antes de jugar. Comparamos 48-redraw, 64-confederaciones y 64-Elo con los mismos 300 sorteos por escenario ya utilizados en N04/N05. Un valor menor de nuestras dos métricas indica mayor paridad.

N06 no mide incentivos ni resultados deportivos: mide diferencias de fortaleza según los ratings adoptados.'''),
    ('Qué medimos',r'''La métrica principal es CB1A, adaptada a los Elo efectivos de cada enfrentamiento. Si $g$ es la diferencia absoluta de Elo efectivo, calculamos $W=1/(1+10^{-g/400})$ y el desequilibrio $2W-1$. CB1A es su promedio sobre todos los partidos del grupo y luego sobre todos los grupos. Va de 0 (igualdad) hacia 1 (gran desequilibrio). W es una expectativa Elo, no la probabilidad literal de ganar en 90 minutos.

La formulación procede de Csató y Petróczy (2025), sección 4.1, DOI [10.1007/s10479-025-06780-9](https://doi.org/10.1007/s10479-025-06780-9). Su corrección posterior, DOI [10.1007/s10479-025-06833-z](https://doi.org/10.1007/s10479-025-06833-z), corrige otras tablas y no modifica esta definición.

Canadá, México y Estados Unidos reciben +100 Elo únicamente contra un no anfitrión. Entre anfitriones no se suma ventaja. Nuestra aplicación de CB1A usa ese ajuste por partido.

La segunda métrica principal es el promedio de la diferencia absoluta de Elo **efectivo** entre los rivales, en puntos Elo. Ambas medidas incorporan así las mismas condiciones del modelo. Conservamos `media_gap_elo_base` como indicador secundario de la fortaleza original de las selecciones.'''),
    ('Por qué 300 sorteos y no 300 × 60 observaciones', '''Una vez fijados los grupos y los Elo, estas métricas quedan determinadas: cada grupo de cuatro tiene seis enfrentamientos. Repetir 60 veces los marcadores no modifica CB1A ni el gap. Contar esas repeticiones como observaciones nuevas reduciría artificialmente la incertidumbre.

Por eso tenemos 300 observaciones por escenario, 900 en total, y evaluamos 79.200 enfrentamientos. Conservamos los 300 sorteos del diseño compartido, cuya cantidad se había elegido al revisar N04. N06 necesitaba comprobar su propia precisión, no heredar automáticamente los umbrales de stakeless.'''),
    ('Incertidumbre y revisión de precisión', '''Calculamos IC95% con t de Student para medias y Welch para diferencias entre escenarios independientes. El 95% es una convención de cobertura, no una probabilidad del 95% de que el valor fijo esté dentro de un intervalo ya observado. Estos intervalos describen error Monte Carlo condicionado al modelo y al muestreo; no incluyen incertidumbre de ratings, calibración ni posible sesgo de mezcla MCMC.

Revisamos los primeros 50, 100, 200 y 300 sorteos de cada escenario. Los prefijos se solapan: son un diagnóstico de estabilidad, no cuatro experimentos independientes ni una prueba de convergencia MCMC.

Para interpretar los resultados de esta auditoría adoptamos **referencias retrospectivas** de semiancho de 0,002 unidades CB1A y 1 punto Elo. No fueron criterios previos para elegir los 300 sorteos. El primero equivale a 0,1 puntos porcentuales en la expectativa Elo media del favorito; el segundo permite informar el gap con error de simulación inferior a un punto Elo. Son tolerancias prácticas, no estándares universales ni diferencias deportivas mínimas demostradas.

Con 200 y con 300 se cumplen las 12 comprobaciones: dos métricas para tres medias y tres diferencias. Conservamos los 300 disponibles por su mayor precisión. No afirmamos que sean el mínimo ni un tamaño óptimo, ni que agregar sorteos deje de aportar información.'''),
    ('Resultados con 300 sorteos', table(means[(means.sorteos==300)&means.metrica.isin(primary)][['escenario','metrica','estimacion','semiancho','ic95_inf','ic95_sup']])),
    ('Comparaciones principales', table(diffs[(diffs.sorteos==300)&diffs.metrica.isin(primary)][['comparacion','metrica','estimacion','ic95_inf','ic95_sup']])),
    ('Por qué 64-conf da resultados distintos según la métrica', '''Frente a 48-redraw, 64-conf tiene un CB1A mayor en 0,005188: un pequeño empeoramiento según esta métrica. En cambio, su brecha efectiva es 0,0498 puntos menor, con IC95% de −0,6049 a +0,5053: no podemos distinguir esa diferencia de cero con este análisis. Esto no demuestra equivalencia.

No hay contradicción: CB1A transforma cada diferencia Elo con una función no lineal y acotada. Dos conjuntos de partidos pueden tener un gap promedio parecido y distinta distribución de enfrentamientos equilibrados o muy desiguales; por eso pueden tener CB1A distintos. Ambas métricas principales usan ahora los mismos Elo efectivos: la diferencia entre sus conclusiones proviene de la transformación no lineal y de la distribución de brechas.

Lo comprobamos con una descomposición exacta: la diferencia de CB1A efectivo de +0,005188 se divide en +0,003884 de CB1A calculado sobre Elo base y +0,001304 del ajuste de anfitriones. Por tanto, la diferencia no se explica solamente por la localía. El cálculo sobre Elo base es un diagnóstico algebraico, no un escenario deportivo alternativo.'''),
    ('Conclusión e hipótesis de la tesis', '''64-Elo mejora claramente ambas métricas frente a 48-redraw: CB1A disminuye 0,041826 y el gap promedio baja 26,132 puntos Elo. 64-conf presenta un empeoramiento pequeño en CB1A y no una diferencia concluyente en la brecha efectiva.

Estos resultados no respaldan que ampliar de 48 a 64 selecciones empeore necesariamente la paridad. Bajo nuestros participantes, ratings y reglas de sorteo, el resultado depende del escenario de selección y armado de grupos. La comparación entre los dos escenarios de 64 refuerza esa importancia, pero no identifica por sí sola el efecto causal aislado de cada regla.

La paridad de N06 es previa al juego. No demuestra cómo serán los marcadores reales ni cómo cambiará el esfuerzo de los equipos.'''),
    ('Validaciones, reproducibilidad y alcance del cierre', '''Se verificaron los 900 sorteos completos, comparando el módulo detallado, el cálculo canónico y una referencia independiente basada en la identidad tanh(log(10) × gap / 800). También se contrastó cada enfrentamiento, el promedio por grupos y la descomposición del ajuste de anfitriones. Las diferencias fueron únicamente redondeos numéricos menores que 10⁻¹². CB1A y la brecha base histórica se preservan; la brecha efectiva pasa a ser principal. Los resultados de N04 y N05 no cambian.

Los sorteos provienen del diseño previamente validado: 300 válidos y distintos por escenario. La unicidad no demuestra por sí sola uniformidad o independencia perfecta; se mantiene el alcance de la auditoría MCMC de N03.

Para reproducir: `python -m scripts.audit_n06 --solo-elo`, `python -m scripts.document_n06_audit` y `python -m pytest -q tests/test_auditoria_n06.py tests/test_actualizacion_n06.py`. Los archivos en `Resultados/auditoria_n06/` guardan validaciones por sorteo, prefijos, diferencias, distribución de gaps, descomposición y hashes de entradas.

No se detectaron errores de cálculo que requieran nuevas simulaciones. Ampliar la muestra para diferencias más pequeñas o estudiar incertidumbre de ratings queda como extensión opcional, no como tarea necesaria para estos resultados. La validación remota del nuevo commit debe consultarse en GitHub Actions; no se presume aprobada por estas comprobaciones locales.''')]
    distribution=pd.read_csv(OUT/'distribucion_gaps_efectivos_resumen.csv') if (OUT/'distribucion_gaps_efectivos_resumen.csv').exists() else None
    if distribution is not None:
        sections.insert(7,('Figura 6.2: brechas efectivas por intervalos', 'Los 79.200 enfrentamientos de los 900 sorteos se agrupan en 0–199, 200–399 y 400 puntos o más de Elo efectivo. Los porcentajes se calculan dentro de cada escenario; cada barra suma el 100%.\n\n'+table(distribution[['escenario','tramo','n','porcentaje']])))
    summary='\n\n'.join(('# ' if i==0 else '## ')+title+'\n\n'+body for i,(title,body) in enumerate(sections))+'\n'
    (ROOT/'docs/resumen_N06.md').write_text(summary)
    report=summary+'\n## Auditoría de prefijos completa\n\n'+table(checks[['tipo','escenario','comparacion','sorteos','metrica','estimacion','semiancho','objetivo','cumple']].fillna(''))+'\n'
    (ROOT/'docs/auditoria_N06.md').write_text(report)
    plt.rcParams['svg.hashsalt']='n06-audit'
    fig,axes=plt.subplots(1,2,figsize=(12,4))
    for ax,m,title in zip(axes,primary,['CB1A: menor indica más paridad','Brecha Elo efectiva promedio']):
        for s,g in means[means.metrica==m].groupby('escenario'):
            ax.errorbar(g.sorteos,g.estimacion,yerr=g.semiancho,marker='o',capsize=3,label=s)
        ax.set_title(title);ax.set_xlabel('Sorteos por escenario');ax.grid(alpha=.2)
    axes[0].legend(fontsize=7);fig.tight_layout();fig.savefig(OUT/'precision_prefijos.svg',metadata={'Date':None});plt.close(fig)
    path=ROOT/'notebooks/06_paridad_competitiva.ipynb';book=nb.read(path,as_version=4)
    cells=[nb.v4.new_code_cell("from pathlib import Path\nimport json\nimport pandas as pd\nfrom IPython.display import display, SVG\nROOT = Path.cwd() if (Path.cwd()/'Resultados').exists() else Path.cwd().parent\nAUD = ROOT/'Resultados/auditoria_n06'")]
    for title,body in sections:
        cells.append(nb.v4.new_markdown_cell('## '+title+'\n\n'+body))
        if title=='Incertidumbre y revisión de precisión':cells.append(nb.v4.new_code_cell("precision = pd.read_csv(AUD/'precision.csv')\ndisplay(precision[precision.sorteos == 300])\ndisplay(SVG(filename=str(AUD/'precision_prefijos.svg')))"))
    cells.append(nb.v4.new_code_cell("audit = json.loads((AUD/'manifest.json').read_text())\nv = pd.read_csv(AUD/'validacion_900.csv')\nassert len(v) == 900 and v.n_partidos.sum() == 79200\nassert audit['resultados_canonicos_sin_cambios']\nassert audit['error_max_cb'] < 1e-12 and audit['error_max_gap'] < 1e-12\nimport hashlib\nfor path, sha in audit['entradas_sha256'].items():\n    assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest() == sha\ndisplay(audit)"))
    cells.append(nb.v4.new_code_cell("from IPython.display import Image\ndisplay(Image(filename=str(ROOT/'Resultados/actuales/Distribución de diferencias absolutas de Elo.png')))"))
    for i,cell in enumerate(cells):cell.id=f'n06-{i:02d}'
    book.cells=cells;nb.write(book,path)
if __name__=='__main__':main()
