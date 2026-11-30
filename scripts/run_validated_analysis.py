#!/usr/bin/env python3
"""Entrada actual +100: detector informativo y 60 torneos por sorteo.

Las funciones *_legacy y run_pilot son referencias del diseño anterior.
La ejecución principal delega en run_refined_analysis.
Puntos de control por sorteo/lote.
python -m scripts.run_validated_analysis [--pilot]
Las semillas publicadas preservan el diseño histórico; N06 comparte los 900 sorteos.
"""
import argparse,json,hashlib,os
from pathlib import Path
import numpy as np,pandas as pd
from scripts.inputs import load_inputs,ROOT
from src.monte_carlo import PreparedDraw
from src.modelo_partido import elos_efectivos,elo_expected_score
from src.estadistica import resumir,intervalo
OUT=ROOT/'Resultados/actuales';OUT.mkdir(parents=True,exist_ok=True)
M4=['tasa_equipos_stakeless','tasa_equipos_ya_clasificados','tasa_equipos_ya_eliminados','tasa_partidos_stakeless','tasa_partidos_debilmente_stakeless','tasa_partidos_fuertemente_stakeless','weighted_stakeless_equipo']
M5=['tasa_equipos_dependencia_intergrupal','tasa_partidos_con_dependencia_intergrupal','tasa_partidos_colusion_condicional_estricta','tasa_partidos_colusion_robusta_ex_ante']
M6=['cba1_elo_efectivo','media_gap_elo_efectivo']
def atomic(df,path):
    tmp=path.with_suffix('.tmp');df.to_csv(tmp,index=False);tmp.replace(path)
def master_key(s):return 'master48' if s.startswith('48') else 'master64_conf' if s=='64_confederaciones' else 'master64_elo'
def parity(g,m):
    from itertools import combinations
    elo=m.set_index('team_name')['elo_rating_2026-06-10'].to_dict();cb=[];gap=[];gap_eff=[]
    for teams in g.values():
        for a,b in combinations(teams,2):
            ea,eb=elos_efectivos(a,b,elo[a],elo[b]);w=elo_expected_score(ea,eb)
            cb.append(2*max(w,1-w)-1);gap.append(abs(elo[a]-elo[b]));gap_eff.append(abs(ea-eb))
    return dict(cba1_elo_efectivo=np.mean(cb),media_gap_elo_efectivo=np.mean(gap_eff),media_gap_elo_base=np.mean(gap))
def run_points_legacy(pilot=False):
    x=load_inputs();draws=json.loads((ROOT/'Datos/diseno/sorteos.json').read_text())
    digest=hashlib.sha256()
    for p in sorted(list((ROOT/'src').glob('*.py'))+list((ROOT/'Datos/processed').glob('*.csv'))+list((ROOT/'Datos/diseno').glob('*.json'))):digest.update(p.read_bytes())
    version=digest.hexdigest();cache=OUT/'checkpoints'/version;cache.mkdir(parents=True,exist_ok=True)
    jobs=[dict(scenario='48_grupos_reales',draw_id=0,groups=x['grupos48'],tournament_seeds=json.loads((ROOT/'Datos/diseno/semillas_48_real.json').read_text()))]+draws
    frames4=[];frames5=[];rows6=[]
    for j,d in enumerate(jobs):
        s=d['scenario'];sid=d['draw_id'];m=x[master_key(s)];p4=cache/f'{s}_{sid}_n04.csv';p5=cache/f'{s}_{sid}_n05.csv'
        if p4.exists() and p5.exists():a=pd.read_csv(p4);b=pd.read_csv(p5)
        else:
            prepared=PreparedDraw(d['groups'],m,x['bloques48'] if s.startswith('48') else None);a=[];b=[]
            for rep,seed in enumerate(d['tournament_seeds'],1):
                r4,r5,_=prepared.simulate(seed)
                common=dict(escenario=s,sorteo_id=sid,rep=rep,seed_torneo=seed,host_advantage_elo=100,seed_sorteo=d.get('seed',0),mcmc_steps=d.get('steps',0))
                a.append(dict(**common,**r4));b.append(dict(**common,**r5))
            a=pd.DataFrame(a);b=pd.DataFrame(b);atomic(a,p4);atomic(b,p5)
        frames4.append(a);frames5.append(b)
        if sid:rows6.append(dict(escenario=s,sorteo_id=sid,seed_sorteo=d['seed'],host_advantage_elo=100,**parity(d['groups'],m)))
        if j%100==0:print('Completados',j,'/',len(jobs),flush=True)
    for name,df,metrics in [('n04',pd.concat(frames4),M4),('n05',pd.concat(frames5),M5),('n06',pd.DataFrame(rows6),M6)]:
        df=df.reset_index(drop=True);atomic(df,OUT/f'corridas_{name}.csv')
        summary,diff=resumir(df,metrics);atomic(summary,OUT/f'resumen_{name}.csv');atomic(diff,OUT/f'diferencias_{name}.csv')
    pd.Series(dict(source_sha256=version,host_advantage_elo=100,fixed=2000,draws_per_scenario=300,replicates=15)).to_json(OUT/'manifest.json')
    validate(draws)
    if pilot:run_pilot(x,draws)
def validate(draws):
    integrity=[]
    for s in sorted(set(d['scenario'] for d in draws)):
        ds=[d for d in draws if d['scenario']==s]
        signatures=[tuple(sorted(tuple(sorted(v)) for v in d['groups'].values())) for d in ds]
        assert len(ds)==len(set(signatures))==300
        integrity.append(dict(escenario=s,sorteos=300,particiones_distintas=len(set(signatures))))
    for name in ['n04','n05']:
        df=pd.read_csv(OUT/f'corridas_{name}.csv');assert len(df)==15500
        assert not df.duplicated(['escenario','sorteo_id','rep']).any()
        assert (df.host_advantage_elo==100).all()
        assert len(df[df.escenario=='48_grupos_reales'])==2000
        for s,g in df[df.sorteo_id>0].groupby('escenario'):
            assert g.sorteo_id.nunique()==300 and (g.groupby('sorteo_id').size()==15).all()
        if name=='n05':
            assert (df[df.escenario.str.startswith('64')][M5[:2]]==0).all().all()
            assert (df[M5[3]]<=df[M5[2]]).all()
    a=pd.read_csv(OUT/'corridas_n04.csv');b=pd.read_csv(OUT/'corridas_n05.csv')
    assert a[['escenario','sorteo_id','rep','seed_torneo']].equals(b[['escenario','sorteo_id','rep','seed_torneo']])
    checks=[]
    for table in ['resumen_n04','diferencias_n04']:
        df=pd.read_csv(OUT/f'{table}.csv')
        if table.startswith('resumen'):df=df[df.escenario=='48_grupos_reales']
        for metric,target in [('tasa_partidos_stakeless',.005),('weighted_stakeless_equipo',.003)]:
            for _,r in df[df.metrica==metric].iterrows():checks.append(dict(estimando=r.get('escenario',r.get('comparacion')),metrica=metric,objetivo=target,semiancho=r.semiancho,cumple=bool(r.semiancho<=target)))
    atomic(pd.DataFrame(checks),OUT/'precision.csv');atomic(pd.DataFrame(integrity),OUT/'integridad_sorteos.csv')
    print(pd.DataFrame(checks).to_string(index=False),flush=True)
def run_pilot(x,draws):
    # 60 sorteos de control independientes de la muestra principal, 60 torneos cada uno.
    controls=json.loads((ROOT/'Datos/diseno/control_piloto.json').read_text());rows=[]
    children=np.random.SeedSequence(2026102905).spawn(len(controls))
    for i,(d,child) in enumerate(zip(controls,children)):
        s=d['scenario'];p=PreparedDraw(d['groups'],x[master_key(s)],x['bloques48'] if s.startswith('48') else None)
        for rep,seed in enumerate(child.generate_state(60),1):
            a,b,_=p.simulate(int(seed));rows.append(dict(escenario=s,sorteo_id=d['draw_id'],rep=rep,seed_torneo=int(seed),**{k:a[k] for k in M4},**{k:b[k] for k in M5}))
        if i%30==0:print('Piloto',i,'/',len(controls),flush=True)
    df=pd.DataFrame(rows);atomic(df,OUT/'piloto_replicas.csv');result=[]
    for s,g in df.groupby('escenario'):
        for metric in M4+M5:
            full=g.groupby('sorteo_id')[metric].mean();within=g.groupby('sorteo_id')[metric].var().mean()
            between=max(0,float(full.var(ddof=1)-within/60))
            for r in [5,10,15,30,60]:
                mean=g[g.rep<=r].groupby('sorteo_id')[metric].mean();delta=intervalo(mean-full)
                result.append(dict(escenario=s,metrica=metric,replicas=r,media=mean.mean(),var_dentro=within,var_entre=between,
                    se_proyectado_300=np.sqrt((between+within/r)/300),fraccion_var_deportiva=(within/r)/(between+within/r) if between+within/r else 0,
                    diferencia_vs_60=delta['estimacion'],delta_ic95_inf=delta['ic95_inf'],delta_ic95_sup=delta['ic95_sup']))
    atomic(pd.DataFrame(result),OUT/'convergencia_replicas.csv')
def run(pilot=False):
    """Entrada vigente; --pilot se conserva por compatibilidad de comandos."""
    from scripts.run_refined_analysis import run as run_refined
    return run_refined()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--pilot',action='store_true');run(p.parse_args().pilot)
