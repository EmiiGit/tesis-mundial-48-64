"""Documentación y figura reproducibles de la auditoría, sin modificar métricas."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scripts.audit_n05_precision import OUT
from scripts.inputs import ROOT
from scripts.run_validated_analysis import M4,M5

def main():
    means=pd.read_csv(OUT/'medias_prefijos.csv');diff=pd.read_csv(OUT/'diferencias_prefijos.csv');checks=pd.read_csv(OUT/'precision_final.csv')
    manifest=json.loads((OUT/'manifest.json').read_text());dep=manifest['dependencia']
    aliases={'48_grupos_reales':'48-real','48_redraw_estructural':'48-redraw','64_confederaciones':'64-conf','64_elo_puro':'64-Elo'}
    names={M5[0]:'Equipos con posible dependencia',M5[1]:'Partidos con posible dependencia',M5[2]:'Oportunidad condicional estricta',M5[3]:'Oportunidad robusta estricta'}
    table='| Escenario | Métrica | Estimación (%) | Semiancho IC95% (pp) |\n|---|---|---:|---:|\n'
    for _,v in checks[(checks.notebook=='n05')&(checks.tipo=='media')].iterrows():
        zero=v.estimacion==0 and v.semiancho==0
        table+=f'| {aliases[v.escenario]} | {names[v.metrica]} | {v.estimacion*100:.4f} | '+('0 estructural; ver demostración' if zero else f'{v.semiancho*100:.4f}')+' |\n'
    witnesses=json.loads((OUT/'dependencia_testigos.json').read_text())
    example=[w for w in witnesses if w['sorteo']==1 and w['rep']==1 and w['grupo']=='B']
    ex='| Equipo | Marcadores propios J3 (orden del fixture) | Terceros superiores: clasifica / elimina |\n|---|---|---|\n'
    for w in example:ex+=f"| {w['equipo']} | {w['j3_propia']} | {w['terceros_superiores_clasifica']} / {w['terceros_superiores_elimina']} |\n"
    report=f'''# Auditoría de precisión y alcance de N04/N05 — 29 de octubre de 2026

## Resultado y alcance
Se conservan 2.000 torneos 48-real y 300 sorteos × 60 torneos por escenario estructural.
No se generaron torneos nuevos ni se modificaron los detectores o los resultados canónicos.
Se releyeron 56.000 filas por notebook y se reprodujeron 12 torneos existentes para buscar testigos.
Se verifica suficiencia para los criterios descritos, no optimalidad ni convergencia exacta.

## Criterios de precisión y su procedencia
N04 mantiene sus seis controles previos: media 48-real y dos diferencias 64 menos 48-redraw, para tasa de partidos stakeless (0,005 = 0,5 pp) e índice ponderado (0,003 unidades).
N05 adopta en esta auditoría una referencia absoluta de 0,005 para sus medias y diferencias. Para las oportunidades de colusión no nulas se añade un control descriptivo de semiancho relativo ≤10% del valor absoluto de la estimación. El segundo evita que una tolerancia absoluta parezca suficiente cuando el evento es muy raro. Son elecciones prácticas, retrospectivas y explícitas; no estándares universales ni hipótesis de relevancia deportiva. Los resultados finales ya eran conocidos antes de adoptar esta referencia N05: no es prerregistro.

Se usan IC95% marginales (no cobertura simultánea de todas las tablas), t entre unidades independientes y Welch entre escenarios independientes. En los diseños estructurales la unidad es el promedio de cada sorteo. Los intervalos describen error Monte Carlo bajo el modelo; no incertidumbre de calibración, sesgo del detector ni garantía de uniformidad/mixing del MCMC.

## Precisión obtenida
Los seis controles N04 se cumplen. Todas las 10 medias N05 no nulas y las 8 diferencias respecto de 48-redraw cumplen ±0,5 pp. Las oportunidades no nulas y sus diferencias cumplen además la referencia relativa de 10%.
El mayor margen N05 es 0,4026 pp (partidos con dependencia, 48-real). En la comparación estructural, el mayor margen de las diferencias es 0,1965 pp. Los ceros de 64 se justifican por construcción/demostración, no por un intervalo t degenerado.

{table}

## Prefijos y elección del tamaño
Se evalúan D=50/100/200/300 y R=15/30/60, conservando el orden de sorteo y réplicas originales. En 48-real se evalúan 250/500/1000/1500/2000. Son prefijos compartidos: no constituyen experimentos independientes ni demuestran convergencia universal. No se eligió un punto de parada después de cada pequeño lote.

Para 48-real, el mayor margen N05 es 0,7996 pp con 500, 0,5737 con 1.000, 0,4662 con 1.500 y 0,4026 con 2.000. Por lo tanto, 1.000 suficientes para los objetivos N04 no implica suficiencia N05. Conservamos los 2.000: cumplen ambos conjuntos de criterios; no se afirma que sean el mínimo necesario.

Para las diferencias N05, con 50×60 el mayor margen es 0,5465 pp; con 100×60, 0,3515 pp; con 300×60, 0,1965 pp. Existen diseños menores que cumplen esta referencia. No justificamos 300×60 como un mínimo ni hacemos una historia ficticia de selección: es el diseño ya ejecutado, respaldado ahora también por N05, que aporta mayor precisión y permite comparación común con N04.

Hay cambios pequeños pero detectables: en 48-redraw la oportunidad robusta sube 0,1500 pp de 15 a 60 réplicas (IC95% emparejado ±0,1039 pp); de 30 a 60 cambia 0,0269 ±0,0589 pp. También hay otras diferencias de prefijos que excluyen cero. Estabilidad práctica no significa que todos los cambios sean estadísticamente indistinguibles de cero. Las conclusiones de signo 64 menos 48-redraw se mantienen en la grilla examinada.

## Qué aportaría ampliar sorteos o repeticiones
Se estima la varianza deportiva como el promedio de las varianzas dentro de cada sorteo, y la varianza entre sorteos como varianza de sus medias menos varianza deportiva/R (se conserva el valor sin truncar y se trunca en cero sólo para proyecciones).
Bajo sorteos independientes y réplicas condicionalmente independientes:

Var(media global) = (varianza entre sorteos + varianza deportiva/R) / D.

En N05, el ruido deportivo representa aproximadamente 41–58% de la varianza de los promedios de sorteo en 48-redraw, y 87–88% para oportunidades condicionales en 64. En N04 la tasa de partidos stakeless tiene aproximadamente 64% en 48-redraw y 15–16% en 64. No hay una única asignación de presupuesto óptima para todas las métricas.
El CSV de componentes incluye proyecciones de error estándar para 600×60 y 300×120, NO corridas realizadas. A igual número total de torneos, sumar sorteos reduce también el componente entre sorteos; su conveniencia económica depende del costo de generarlos y evaluarlos. No se midió ese costo ni se declara un diseño óptimo.

## Por qué puede aparecer dependencia en cerca de la mitad de los equipos
La tasa canónica 48-redraw es 50,9650%. Cada equipo se marca si existe al menos un patrón W/D/L con posible influencia externa. No exige terminar tercero en el torneo realizado ni pondera la probabilidad de los nueve patrones. Distintos equipos pueden ser terceros en distintos escenarios; por eso no existe un techo del 25% de equipos. Un partido se marca si al menos uno de sus participantes está marcado.

La auditoría diagnóstica tomó los primeros tres sorteos de 48-redraw y las réplicas 1/15/30/60: {dep['equipos']} equipos, {dep['detectados']} marcados. Para {dep['con_testigo']} se construyeron dos terminaciones externas explícitas que cambian la clasificación, manteniendo idénticos todos los marcadores del grupo propio, J1/J2 externas y J3 externas ya conocidas. Se enumeraron goles en {dep['goles_grilla']}; los valores extremos se usan para probar posibilidad, no plausibilidad deportiva. Los testigos, incluidos todos los marcadores, están en `dependencia_testigos.json`.

En los 144 grupos revisados, 44 tienen tres equipos marcados y 7 tienen cuatro. Ejemplo: sorteo 1, réplica 1, grupo B. Son casos separados, no tres terceros simultáneos:

{ex}

**Límite de la validación:** quedan {dep['detectados']-dep['con_testigo']} equipos marcados sin testigo dentro de la grilla. La búsqueda finita no demuestra que sean falsos positivos, ni que sean verdaderos. Las cotas de puntos de terceros pendientes y las comparaciones simbólicas pueden sobreaproximar posibilidades conjuntamente factibles. La muestra es diagnóstica, no aleatoria: no permite estimar una tasa global de falsos positivos ni corregir el 50,9650%. El resultado es válido como tasa del detector conservador, NO como certificación exacta de todas las dependencias realizables.

## Demostración: oportunidad robusta estricta imposible en 64
Supuestos: grupo de cuatro, dos clasificados, 3/1/0 puntos, dos partidos finales simultáneos y definición por W/D/L. Los desempates deben respetar puntos totales. Sean A–B y C–D los encuentros, con puntos previos a,b,c,d.

1. Si el resultado protector es victoria de A, B termina con b. Para garantizar que ambos avancen ante cualquiera de los resultados de C–D es necesario c+3≤b y d+3≤b. Si B empata o gana, suma al menos un punto y supera estrictamente a C y D bajo cualquier resultado externo al partido. Si pierde, ya está garantizado por hipótesis. B no tiene alternativa W/D/L en la que pierda la garantía: falla la condición estricta. La victoria de B es simétrica.
2. Si el resultado protector es empate, ambos terminan con a+1,b+1. Garantizarlos ante victoria de C o de D exige c+3≤min(a+1,b+1) y d+3≤min(a+1,b+1), es decir c,d≤min(a,b)−2. Ahora fijemos empate en C–D: C y D quedan con a lo sumo min(a,b)−1. A y B los superan incluso si pierden su propio partido. Nadie pierde la garantía al cambiar W/D/L bajo ese contexto: vuelve a fallar la condición estricta.

Se agotan los tres resultados propios. La demostración no depende de Elo, localía, número de simulaciones ni desempate particular. Un chequeo exhaustivo complementario examina las 81 historias W/D/L de J1/J2 × 2 partidos × 3 resultados propios. Relaja todos los desempates a favor de ambos participantes cuando es conjuntamente compatible con puntos, y no encuentra candidatos que satisfagan siquiera las condiciones necesarias.

Por tanto, el cero de oportunidades **robustas estrictas bajo esta definición** en 64 es estructural. No implica ausencia de oportunidades condicionales, de acuerdos reales o de otras definiciones de colusión. En 48 sí hay oportunidades robustas porque puede avanzar un tercer equipo.

## Ceros e incertidumbre
El intervalo t [0,0] no demuestra imposibilidad cuando todos los valores muestrales son cero. Si no existiera la demostración anterior, una referencia unilateral conservadora bajo sorteos iid sería 1−0,05^(1/300)=0,9936% para la probabilidad de que un sorteo de 60 torneos tenga al menos un evento. También acota conservadoramente la tasa media de partidos, porque ésta no supera el indicador de algún evento en el lote. No debe calcularse como si los 18.000 torneos fueran iid. En este caso la demostración y la ausencia por construcción de dependencia externa sustituyen esa lectura puramente muestral.

## Definiciones y antecedentes
El indicador de posible dependencia intergrupal es una definición operativa de esta tesis, no una fórmula atribuida literalmente a otro autor ni una contribución novedosa demostrada. Chater et al. (2021), sección 5.2, discuten la asimetría informativa de los mejores terceros; Csató y Gyimesi, sección 3.4, usan cotas stakeless según información de clasificación como tercero. Son antecedentes conceptuales, no equivalencias de indicadores.

Para cada equipo, D_i=1 si existe uno de los nueve escenarios donde el detector identifica posible influencia de grupos pendientes. La tasa de equipos promedia D_i y la de partidos promedia el indicador de al menos un participante marcado.
Para A–B, Q_i(r,s) certifica clasificación. Se exige Q_A(r,s) y Q_B(r,s), y que cada equipo tenga alguna alternativa propia que pierda esa garantía, fijado s. Condicional: existe r y existe s; robusta estricta: existe el mismo r para todo s. Las alternativas de cada equipo pueden diferir y depender de s. Pérdida de garantía no equivale a eliminación segura; ninguna definición demuestra un equilibrio, pacto efectivo o disminución real del esfuerzo.

Referencias verificadas:
- Chater, Arrondel, Gayant y Laslier (2021). *Fixing match-fixing: Optimal schedules to promote competitiveness*. EJOR 294, 673–683. DOI: 10.1016/j.ejor.2021.02.006. Texto: https://arxiv.org/pdf/1810.09782
- Csató y Gyimesi. *Increasing competitiveness by imbalanced groups: The example of the 48-team FIFA World Cup*. DOI: 10.1016/j.ejor.2025.11.025. Publicación online 2025; edición 2026.
- Guyon (2018). *What a fairer 24 team UEFA Euro could look like*. JSA 4, 297–317. DOI: 10.3233/JSA-180219. Sus medidas de ventaja de cuadro no sustituyen la dependencia clasificatoria aquí medida.

## Estado y pendientes reales
Resueltos: auditoría de precisión del diseño actual, explicación y testigos de tasas altas, demostración del cero robusto en 64, atribución y alcance metodológicos.
Limitación documentada: resolver exactamente los {dep['detectados']-dep['con_testigo']} casos sin testigo y cuantificar sobreaproximación global exigiría una auditoría exacta adicional. No es necesario para reportar el indicador como conservador, pero sí antes de interpretarlo como tasa exacta de dependencia realizable. La búsqueda bibliográfica no prueba originalidad.
No se solicita una nueva corrida para cumplir los criterios actuales. No se cambia N01–N03 ni N06.

## Validaciones y reproducción
Ejecutar `python -m scripts.audit_n05_precision`, `python -m scripts.document_n05_audit` y `python -m pytest -q tests`. Luego ejecutar N04 y N05. Los CSV de prefijos y comparaciones emparejadas, componentes de varianza, manifest con hashes de entradas, prueba exhaustiva y testigos quedan en `Resultados/auditoria_n05/`. Las pruebas de testigos usan clasificación numérica y verifican que sólo cambien J3 pendientes. La validación general conserva controles de cronología, robusta⊆condicional, dependencia nula en 64 y tamaños/semillas. No confundir repetición de torneos existentes para verificar con ampliación de muestra.
'''
    (ROOT/'docs/auditoria_precision_N04_N05.md').write_text(report)
    fig,axes=plt.subplots(2,2,figsize=(11,7),layout='constrained')
    chosen=[('n04',M4[3]),('n04',M4[-1]),('n05',M5[1]),('n05',M5[2])]
    for ax,(nb,m) in zip(axes.flat,chosen):
        for r in [15,30,60]:
            g=diff[(diff.notebook==nb)&(diff.metrica==m)&(diff.replicas==r)].groupby('sorteos').semiancho.max()
            scale=1 if m==M4[-1] else 100
            ax.plot(g.index,g.values*scale,marker='o',label=f'{r} torneos/sorteo')
        ax.axhline(.003 if m==M4[-1] else .5,color='black',ls='--',lw=1,label='Referencia')
        ax.set_title('Índice ponderado' if m==M4[-1] else 'Partidos stakeless' if m==M4[3] else names[m],fontsize=10)
        ax.set_xlabel('Sorteos por escenario');ax.set_ylabel('Mayor semiancho (unidades)' if m==M4[-1] else 'Mayor semiancho (pp)');ax.grid(alpha=.2)
    axes[0,0].legend(fontsize=8)
    fig.suptitle('Precisión de diferencias 64 − 48-redraw: prefijos de las corridas existentes')
    fig.savefig(OUT/'precision_prefijos.svg',metadata={'Date':None});plt.close(fig)
if __name__=='__main__':main()
