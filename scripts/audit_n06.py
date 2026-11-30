"""Auditoría de los 900 sorteos N06 existentes; no genera sorteos ni marcadores.
python -m scripts.audit_n06
"""
from itertools import combinations
from pathlib import Path
import hashlib,json
import numpy as np
import pandas as pd
from scripts.inputs import ROOT,load_inputs
from scripts.run_validated_analysis import M6,master_key
from src.metricas_paridad import analizar_grupos_paridad,validar_invariantes_paridad
from src.estadistica import intervalo,diferencia
OUT=ROOT/'Resultados/auditoria_n06'
SCENARIOS=['48_redraw_estructural','64_confederaciones','64_elo_puro']
TARGETS={'cba1_elo_efectivo':.002,'media_gap_elo_efectivo':1.0}
HOSTS={'Canada','Mexico','USA'}

def independent_pairs(groups,master):
    """Referencia independiente: tanh equivale al desequilibrio logístico Elo.
    No reutiliza la función Elo ni el ajuste de anfitriones del motor.
    """
    elo=master.set_index('team_name')['elo_rating_2026-06-10'].to_dict()
    rows=[]
    for group,teams in groups.items():
        for a,b in combinations(teams,2):
            ea,eb=float(elo[a]),float(elo[b]);aa,bb=ea,eb
            if (a in HOSTS) != (b in HOSTS):
                if a in HOSTS:aa+=100
                else:bb+=100
            gap=abs(ea-eb);gap_eff=abs(aa-bb)
            rows.append(dict(grupo=group,equipo_a=a,equipo_b=b,gap_base=gap,gap_efectivo=gap_eff,cb_base=np.tanh(np.log(10)*gap/800),cb_efectivo=np.tanh(np.log(10)*gap_eff/800),hay_anfitrion=(a in HOSTS)!=(b in HOSTS)))
    return pd.DataFrame(rows)

def run(solo_elo=False):
    OUT.mkdir(parents=True,exist_ok=True)
    paths=[ROOT/'Datos/diseno/sorteos_60.json',ROOT/'Resultados/actuales/corridas_n06.csv']
    paths+=list((ROOT/'Datos/processed').glob('equipos_master*.csv'))
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    x=load_inputs();draws=json.loads(paths[0].read_text());canonical=pd.read_csv(paths[1]).set_index(['escenario','sorteo_id'])
    assert len(draws)==len(canonical)==900 and canonical.index.is_unique
    summaries=[];bins=[];validation=[]
    edges=[0,100,200,300,400,float('inf')];labels=['0–99','100–199','200–299','300–399','400+']
    for k,d in enumerate(draws,1):
        s=d['scenario'];sid=d['draw_id'];master=x[master_key(s)];n=4*len(d['groups']);ind=independent_pairs(d['groups'],master)
        if solo_elo:
            # Validar exclusivamente las métricas Elo de N06, sin calcular Poisson.
            from scripts.run_validated_analysis import parity
            from src.modelo_partido import elos_efectivos,elo_expected_score
            elo=master.set_index('team_name')['elo_rating_2026-06-10'].to_dict()
            rows=[]
            for r in ind.itertuples():
                ea,eb=elos_efectivos(r.equipo_a,r.equipo_b,elo[r.equipo_a],elo[r.equipo_b])
                w=elo_expected_score(ea,eb)
                rows.append(dict(equipo_a=r.equipo_a,equipo_b=r.equipo_b,gap_elo_base=abs(elo[r.equipo_a]-elo[r.equipo_b]),gap_elo_efectivo=abs(ea-eb),desequilibrio_elo_efectivo=2*max(w,1-w)-1))
            full=pd.DataFrame(rows);z=parity(d['groups'],master)
        else:
            detailed=analizar_grupos_paridad(d['groups'],master,formato=n,escenario=s)
            validar_invariantes_paridad(detailed,n)
            full=detailed['partidos'];z=detailed['resumen']
        original=canonical.loc[(s,sid)]
        expect=dict(cba1_elo_efectivo=ind.cb_efectivo.mean(),media_gap_elo_efectivo=ind.gap_efectivo.mean())
        for m in M6:
            assert np.isclose(z[m],expect[m],rtol=0,atol=1e-12)
            assert np.isclose(original[m],expect[m],rtol=0,atol=1e-12)
        # Comparar también cada enfrentamiento sin depender del orden de filas.
        key=lambda a,b:tuple(sorted((a,b)))
        ref={key(r.equipo_a,r.equipo_b):r for r in ind.itertuples()}
        max_pair=0.
        for row in full.itertuples():
            r=ref[key(row.equipo_a,row.equipo_b)]
            max_pair=max(max_pair,abs(row.desequilibrio_elo_efectivo-r.cb_efectivo))
            assert abs(row.desequilibrio_elo_efectivo-r.cb_efectivo)<1e-12
            assert row.gap_elo_base==r.gap_base and row.gap_elo_efectivo==r.gap_efectivo
        assert np.isclose(ind.groupby('grupo').cb_efectivo.mean().mean(),expect[M6[0]])
        summaries.append(dict(escenario=s,sorteo_id=sid,**expect,cba1_elo_base=ind.cb_base.mean(),media_gap_elo_base=ind.gap_base.mean(),ajuste_anfitriones_cb=(ind.cb_efectivo-ind.cb_base).mean(),media_W_favorito=(expect[M6[0]]+1)/2,fraccion_partidos_anfitrion=ind.hay_anfitrion.mean()))
        validation.append(dict(escenario=s,sorteo_id=sid,n_partidos=len(ind),error_max_partido=max_pair,error_cb_canonico=abs(original[M6[0]]-expect[M6[0]]),error_gap_canonico=abs(original[M6[1]]-expect[M6[1]])))
        cats=pd.cut(ind.gap_base,edges,right=False,labels=labels)
        for label in labels:
            sub=ind[cats==label];bins.append(dict(escenario=s,sorteo_id=sid,tramo=label,n=len(sub),proporcion=len(sub)/len(ind),contribucion_gap=sub.gap_base.sum()/len(ind),contribucion_cb_base=sub.cb_base.sum()/len(ind)))
        if k%100==0:print('Validados',k,'/900',flush=True)
    detail=pd.DataFrame(summaries);pd.DataFrame(validation).to_csv(OUT/'validacion_900.csv',index=False)
    detail.to_csv(OUT/'diagnosticos_por_sorteo.csv',index=False)
    pd.DataFrame(bins).to_csv(OUT/'distribucion_gaps_por_sorteo.csv',index=False)
    metrics=M6+['cba1_elo_base','media_gap_elo_base','ajuste_anfitriones_cb','media_W_favorito','fraccion_partidos_anfitrion']
    means=[];diffs=[]
    comparisons=[(SCENARIOS[1],SCENARIOS[0]),(SCENARIOS[2],SCENARIOS[0]),(SCENARIOS[1],SCENARIOS[2])]
    for count in [50,100,200,300]:
        samples={s:g.sort_values('sorteo_id').iloc[:count] for s,g in detail.groupby('escenario')}
        for s,g in samples.items():
            for m in metrics:means.append(dict(escenario=s,sorteos=count,metrica=m,**intervalo(g[m])))
        for a,b in comparisons:
            for m in metrics:diffs.append(dict(comparacion=a+' - '+b,sorteos=count,metrica=m,**diferencia(samples[a][m],samples[b][m])))
    means=pd.DataFrame(means);diffs=pd.DataFrame(diffs)
    means.to_csv(OUT/'medias_prefijos.csv',index=False);diffs.to_csv(OUT/'diferencias_prefijos.csv',index=False)
    checks=[]
    for typ,table in [('media',means),('diferencia',diffs)]:
        for row in table[table.metrica.isin(M6)].to_dict('records'):
            checks.append(dict(**row,tipo=typ,objetivo=TARGETS[row['metrica']],cumple=row['semiancho']<=TARGETS[row['metrica']],naturaleza='referencia retrospectiva; no seleccion prerregistrada'))
    pd.DataFrame(checks).to_csv(OUT/'precision.csv',index=False)
    decomposition=[]
    for a,b in comparisons:
        ua=detail[detail.escenario==a];ub=detail[detail.escenario==b]
        delta_eff=ua[M6[0]].mean()-ub[M6[0]].mean();delta_base=ua.cba1_elo_base.mean()-ub.cba1_elo_base.mean();delta_host=ua.ajuste_anfitriones_cb.mean()-ub.ajuste_anfitriones_cb.mean()
        assert np.isclose(delta_eff,delta_base+delta_host,atol=1e-12)
        decomposition.append(dict(comparacion=a+' - '+b,diferencia_cb_efectivo=delta_eff,diferencia_cb_base=delta_base,diferencia_ajuste_anfitriones=delta_host,diferencia_gap_base=ua.media_gap_elo_base.mean()-ub.media_gap_elo_base.mean(),diferencia_gap_efectivo=ua[M6[1]].mean()-ub[M6[1]].mean()))
    pd.DataFrame(decomposition).to_csv(OUT/'descomposicion_cb.csv',index=False)
    pd.DataFrame(bins).groupby(['escenario','tramo'],sort=False)[['proporcion','contribucion_gap','contribucion_cb_base']].mean().reset_index().to_csv(OUT/'distribucion_gaps_resumen.csv',index=False)
    assert before=={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    manifest=dict(entradas_sha256=before,sorteos=900,partidos_verificados=int(pd.DataFrame(validation).n_partidos.sum()),nuevos_sorteos=0,nuevos_torneos=0,objetivos_retroactivos=TARGETS,resultados_canonicos_sin_cambios=True,error_max_cb=float(pd.DataFrame(validation).error_cb_canonico.max()),error_max_gap=float(pd.DataFrame(validation).error_gap_canonico.max()))
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False))
    print(json.dumps(manifest,indent=2),flush=True)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--solo-elo',action='store_true',help='Verifica los 79.200 pares con el motor Elo, sin calcular probabilidades Poisson auxiliares')
    run(parser.parse_args().solo_elo)
