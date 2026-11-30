"""Auditoría retrospectiva, sin nuevos torneos. python -m scripts.audit_n05_precision.
Prefijos compartidos no son experimentos independientes ni regla secuencial de parada.
"""
import hashlib,json
from itertools import product
import numpy as np
import pandas as pd
from scripts.inputs import ROOT,load_inputs
from scripts.run_validated_analysis import M4,M5
from src.estadistica import intervalo,diferencia
from src.detector_estados import FIXTURE,J3,OUTCOMES,numeric_ranking
from src.monte_carlo_mejorado import PreparedDraw
OUT=ROOT/'Resultados/auditoria_n05'

def precision():
    rows=[];diffs=[];variance=[];paired=[];zeros=[];hashes={}
    for nb,metrics in [('n04',M4),('n05',M5)]:
        path=ROOT/f'Resultados/actuales/corridas_{nb}.csv.gz'
        hashes[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
        df=pd.read_csv(path)
        assert len(df)==56000 and not df.duplicated(['escenario','sorteo_id','rep']).any()
        for s,g in df.groupby('escenario'):
            if s=='48_grupos_reales':
                g=g.sort_values('rep')
                for n in [250,500,1000,1500,2000]:
                    for m in metrics:rows.append(dict(notebook=nb,escenario=s,sorteos=0,replicas=n,metrica=m,**intervalo(g.iloc[:n][m])))
                continue
            for m in metrics:
                a=g.pivot(index='sorteo_id',columns='rep',values=m).sort_index().to_numpy()
                assert a.shape==(300,60) and np.isfinite(a).all()
                within=np.var(a,axis=1,ddof=1).mean();vmean=a.mean(1).var(ddof=1)
                raw_between=vmean-within/60;between=max(0.,raw_between)
                variance.append(dict(notebook=nb,escenario=s,metrica=m,var_deportiva=within,var_entre_sorteos_sin_truncar=raw_between,var_entre_sorteos=between,fraccion_ruido_deportivo_en_var_media=(within/60)/vmean if vmean else np.nan,se_modelo=np.sqrt((between+within/60)/300),se_si_600x60=np.sqrt((between+within/60)/600),se_si_300x120=np.sqrt((between+within/120)/300)))
                for d in [50,100,200,300]:
                    for r in [15,30,60]:
                        rows.append(dict(notebook=nb,escenario=s,sorteos=d,replicas=r,metrica=m,**intervalo(a[:d,:r].mean(1))))
                for r in [15,30]:paired.append(dict(notebook=nb,escenario=s,metrica=m,comparacion=f'60 - {r}',**intervalo(a.mean(1)-a[:,:r].mean(1))))
                if not a.any():
                    # Y=1 si al menos un evento en el lote de 60 de un sorteo.
                    # P(evento en torneo) <= P(Y=1); no trata 18000 torneos como iid.
                    zeros.append(dict(notebook=nb,escenario=s,metrica=m,sorteos=300,limite_superior_unilateral_95=1-.05**(1/300),unidad='sorteo con al menos un evento entre 60 torneos',supuesto='sorteos independientes e identicamente distribuidos; limite conservador para tasa media por torneo'))
        for d in [50,100,200,300]:
            for r in [15,30,60]:
                sub=df[(df.sorteo_id>0)&(df.rep<=r)]
                means={s:g.groupby('sorteo_id')[metrics].mean().sort_index().iloc[:d] for s,g in sub.groupby('escenario')}
                for s in ['64_confederaciones','64_elo_puro']:
                    for m in metrics:diffs.append(dict(notebook=nb,comparacion=s+' - 48_redraw_estructural',sorteos=d,replicas=r,metrica=m,**diferencia(means[s][m],means['48_redraw_estructural'][m])))
    tables={'medias_prefijos':rows,'diferencias_prefijos':diffs,'componentes_varianza':variance,'cambios_emparejados':paired,'ceros_limite_muestral':zeros}
    for name,values in tables.items():pd.DataFrame(values).to_csv(OUT/f'{name}.csv',index=False)
    checks=[]
    for kind,values in [('media',rows),('diferencia',diffs)]:
        for v in values:
            full=(v['sorteos']==300 and v['replicas']==60) or (v['sorteos']==0 and v['replicas']==2000)
            if not full:continue
            m=v['metrica'];nb=v['notebook'];mu=v['estimacion'];h=v['semiancho']
            if nb=='n04':
                if m not in [M4[3],M4[-1]] or (kind=='media' and v['sorteos']!=0):continue
                target=.003 if m==M4[-1] else .005
            else:target=.005
            # Referencia adicional para eventos poco frecuentes: 10% del valor absoluto.
            rel=h/abs(mu) if mu else np.nan
            relative_applies=nb=='n05' and m in M5[2:] and mu!=0
            checks.append(dict(**v,tipo=kind,objetivo_absoluto=target,cumple_absoluto=h<=target,margen_relativo=rel,control_relativo_aplica=relative_applies,cumple_relativo_10pct=(rel<=.1) if relative_applies else None,referencia='retrospectiva N05; no prerregistrada' if nb=='n05' else 'objetivos previos N04',cero_no_es_ic_de_certeza=(mu==0 and h==0)))
    pd.DataFrame(checks).to_csv(OUT/'precision_final.csv',index=False)
    return hashes

def robust_points_exhaustive():
    """Condiciones NECESARIAS, permiten cualquier desempate favorable conjunto.
    Si ni esta relajación admite robustez, ningún desempate puede producirla.
    """
    candidates=[]
    for pre in product(range(3),repeat=4):
        p=np.zeros(4,int)
        for (a,b),o in zip(FIXTURE,pre):p[a]+=OUTCOMES[o][0];p[b]+=OUTCOMES[o][1]
        finals=[]
        for r,s in product(OUTCOMES,repeat=2):
            t=p.copy()
            for (a,b),(pa,pb) in zip(J3,(r,s)):t[a]+=pa;t[b]+=pb
            finals.append(t)
        finals=np.asarray(finals).reshape(3,3,4)
        for match,(a,b) in enumerate(J3):
            f=finals if match==0 else finals.transpose(1,0,2)
            other=[i for i in range(4) if i not in (a,b)]
            for r in range(3):
                both_possible=all(max(f[r,s,other])<=min(f[r,s,a],f[r,s,b]) for s in range(3))
                # Perder garantía requiere que al menos dos rivales puedan igualar/superar.
                alternatives=all(any(sum(f[v,s,j]>=f[v,s,i] for j in range(4) if j!=i)>=2 for v in range(3) if v!=r) for s in range(3) for i in (a,b))
                if both_possible and alternatives:candidates.append((pre,match,r))
    assert not candidates,candidates
    return dict(historias_WDL=81,partidos_por_historia=2,resultados_propios=3,candidatos_necesarios=0,alcance='top 2, grupos de cuatro, puntos 3/1/0, robustez estricta por WDL; cualquier desempate que respete puntos')

def dependency_witnesses():
    """12 torneos EXISTENTES: sorteos 1-3, réplicas 1/15/30/60.
    Búsqueda finita de testigos con goles 0..6,12,30,100; no es detector exacto ni estimador de falsos positivos.
    Se fija el marcador propio completo; se cambian sólo J3 externas pendientes.
    """
    x=load_inputs();draws=json.loads((ROOT/'Datos/diseno/sorteos_60.json').read_text())
    records=[];witnesses=[];groups=[]
    goal_values=tuple(range(7))+(12,30,100)
    future=[(v[:2],v[2:]) for v in product(goal_values,repeat=4)]
    current=pd.read_csv(ROOT/'Resultados/actuales/corridas_n05.csv.gz')
    for draw in [d for d in draws if d['scenario']=='48_redraw_estructural'][:3]:
        p=PreparedDraw(draw['groups'],x['master48'],x['bloques48'])
        for rep in [1,15,30,60]:
            _,metrics,raw=p.simulate(draw['tournament_seeds'][rep-1])
            saved=current[(current.escenario==draw['scenario'])&(current.sorteo_id==draw['draw_id'])&(current.rep==rep)].iloc[0]
            for m in M5:assert np.isclose(metrics[m],saved[m],rtol=0,atol=1e-12)
            prior=[tuple(tuple(v) for v in g[:4]) for g in raw['goals']]
            completions=[]
            for j in range(12):
                c=[]
                for fut in future:
                    order,key=numeric_ranking(prior[j]+fut,p.ranks[j]);c.append((order,key,fut))
                completions.append(c)
            for i,label in enumerate(p.labels):
                pending=[j for j,g in enumerate(p.labels) if j!=i and p.blocks[g]>=p.blocks[label]]
                known=[j for j,g in enumerate(p.labels) if p.blocks[g]<p.blocks[label]]
                known_keys=[numeric_ranking(raw['goals'][j],p.ranks[j])[1] for j in known]
                minima={j:min(completions[j],key=lambda z:z[1]) for j in pending}
                maxima={j:max(completions[j],key=lambda z:z[1]) for j in pending}
                found={}
                for order,key,fut in completions[i]:
                    team=order[2]
                    k=sum(v>key for v in known_keys)
                    low=k+sum(minima[j][1]>key for j in pending);high=k+sum(maxima[j][1]>key for j in pending)
                    if low<=7 and high>=8:
                        idx=3*(0 if fut[0][0]>fut[0][1] else 1 if fut[0][0]==fut[0][1] else 2)+(0 if fut[1][0]>fut[1][1] else 1 if fut[1][0]==fut[1][1] else 2)
                        assert raw['flags'][i]['dep'][idx,team],('Testigo omitido',label,team)
                        found.setdefault(team,dict(equipo=p.groups[label][team],j3_propia=fut,clave_tercero=key,terceros_superiores_clasifica=low,terceros_superiores_elimina=high,j3_externas_clasifica={p.labels[j]:minima[j][2] for j in pending},j3_externas_elimina={p.labels[j]:maxima[j][2] for j in pending},j1_j2={g:prior[j] for j,g in enumerate(p.labels)},j3_ya_conocidas={p.labels[j]:raw['goals'][j][4:] for j in known}))
                flags=raw['flags'][i]
                groups.append(dict(sorteo=draw['draw_id'],rep=rep,grupo=label,bloque=p.blocks[label],equipos_marcados=int(flags['depteams'].sum()),equipos_con_testigo=len(found),partidos_marcados=int(flags['deppart'].sum()),escenarios_equipo_marcados=int(flags['dep'].sum())))
                for t,team in enumerate(p.groups[label]):
                    records.append(dict(sorteo=draw['draw_id'],rep=rep,grupo=label,equipo=team,detectado=bool(flags['depteams'][t]),n_escenarios=int(flags['dep'][:,t].sum()),testigo_en_grilla=t in found))
                    if t in found:witnesses.append(dict(sorteo=draw['draw_id'],rep=rep,grupo=label,**found[t]))
            print('Testigos: sorteo',draw['draw_id'],'rep',rep,flush=True)
    pd.DataFrame(records).to_csv(OUT/'dependencia_casos.csv',index=False)
    pd.DataFrame(groups).to_csv(OUT/'dependencia_grupos.csv',index=False)
    (OUT/'dependencia_testigos.json').write_text(json.dumps(witnesses,ensure_ascii=False,separators=(',',':')))
    return dict(torneos_reproducidos=12,equipos=len(records),detectados=sum(r['detectado'] for r in records),con_testigo=sum(r['testigo_en_grilla'] for r in records),sin_testigo_no_demuestra_falso_positivo=True,seleccion='primeros 3 sorteos, replicas 1/15/30/60; diagnostica, no aleatoria',goles_grilla=list(goal_values))

def main():
    OUT.mkdir(exist_ok=True,parents=True)
    hashes=precision();proof=robust_points_exhaustive();dep=dependency_witnesses()
    (OUT/'manifest.json').write_text(json.dumps(dict(entradas_sha256=hashes,robustez64=proof,dependencia=dep,nuevos_torneos=0),ensure_ascii=False,indent=2))
    print(json.dumps(dict(robustez=proof,dependencia=dep),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
