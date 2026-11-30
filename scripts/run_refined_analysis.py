"""Diseño fijado: mismos 900 sorteos, 60 réplicas; 2000 torneos 48-real.
Compara por separado cambio de detector (mismos torneos) y ampliación 15/30/60.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')
import argparse,json,hashlib,time
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
import numpy as np,pandas as pd
from scripts.inputs import ROOT,load_inputs
from scripts.run_validated_analysis import M4,M5,master_key
from src.monte_carlo_mejorado import PreparedDraw
from src.monte_carlo import grupo_metricas
from src.estadistica import resumir,intervalo,unidades
OUT=ROOT/'Resultados/actuales'
BASE=ROOT/'Resultados/base_15_detector_puntos'

def source_hash():
    h=hashlib.sha256()
    paths=sorted(list((ROOT/'src').glob('*.py'))+list((ROOT/'Datos/processed').glob('*.csv'))+list((ROOT/'Datos/diseno').glob('*.json')))
    for p in paths:h.update(p.read_bytes())
    return h.hexdigest()

def atomic(df,path):
    tmp=path.with_suffix(path.suffix+'.tmp')
    df.to_csv(tmp,index=False,compression={'method':'gzip','mtime':0} if str(path).endswith('.gz') else None)
    tmp.replace(path)

def validate_calendar():
    """Para el fixture congelado, J1/J2 de todos los grupos preceden a toda J3."""
    f=pd.read_csv(ROOT/'Datos/processed/fixture_fase_grupos_mundial_2026.csv')
    dt=pd.to_datetime(f.kickoff_datetime_utc,utc=True)
    gap=dt[f.matchday==3].min()-dt[f.matchday<3].max()
    if gap<pd.Timedelta(hours=3):raise ValueError('No puede asumirse que todas las J1/J2 estén terminadas; construir cortes por partido')
    return dict(ultima_j2=str(dt[f.matchday<3].max()),primera_j3=str(dt[f.matchday==3].min()),separacion_horas=gap.total_seconds()/3600,criterio='J1/J2 conocidas para todos; sólo J3 de bloques anteriores finalizadas')

def worker(task):
    d,version=task;s=d['scenario'];sid=d['draw_id'];start=d.get('rep_start',1)
    cache=OUT/'checkpoints'/version;cache.mkdir(parents=True,exist_ok=True)
    tag=f'{s}_{sid}_{start}';path=cache/f'{tag}.json';digest=hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
    if path.exists():
        obj=json.loads(path.read_text());assert obj['design_hash']==digest;return str(path)
    x=load_inputs();p=PreparedDraw(d['groups'],x[master_key(s)],x['bloques48'] if s.startswith('48') else None)
    rows4=[];rows5=[];base4=[];base5=[];transitions=[];goal_hash=hashlib.sha256()
    for rep,seed in enumerate(d['tournament_seeds'],start):
        a,b,raw=p.simulate(seed);goal_hash.update(np.asarray(raw['goals'],dtype=np.int64).tobytes())
        common=dict(escenario=s,sorteo_id=sid,rep=rep,seed_torneo=seed,host_advantage_elo=100,seed_sorteo=d.get('seed',0),mcmc_steps=d.get('steps',0),detector='informativo_v2')
        rows4.append(dict(**common,**a));rows5.append(dict(**common,**b))
        if sid==0 or rep<=15:
            base4.append(dict(**common,**raw['baseline_n04']));base5.append(dict(**common,**raw['baseline_n05']))
            counts=dict(nuevos_clasificados=0,nuevos_eliminados=0,posiciones_resueltas=0)
            third=[sorted(points,reverse=True)[2] for points in raw['final']]
            for i,label in enumerate(p.labels):
                prev=tuple(sorted(third[j] for j,g in enumerate(p.labels) if p.blocks[g]<p.blocks[label])) if p.formato==48 else ()
                old=grupo_metricas(raw['pre'][i],p.formato,prev);new=raw['flags'][i]
                assert np.all(~old['classified']|new['classified']) and np.all(~old['eliminated']|new['eliminated']),('Certificación perdida',s,sid,rep,label)
                counts['nuevos_clasificados']+=int((new['classified']&~old['classified']).sum())
                counts['nuevos_eliminados']+=int((new['eliminated']&~old['eliminated']).sum())
                counts['posiciones_resueltas']+=int((old['position']&~new['position']).sum())
            transitions.append(dict(**common,**counts))
    obj=dict(design_hash=digest,goals_sha256=goal_hash.hexdigest(),n04=rows4,n05=rows5,base4=base4,base5=base5,transitions=transitions)
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(obj));tmp.replace(path)
    return str(path)

def make_jobs():
    x=load_inputs();draws=json.loads((ROOT/'Datos/diseno/sorteos_60.json').read_text())
    fixed=json.loads((ROOT/'Datos/diseno/semillas_48_real.json').read_text())
    jobs=[dict(scenario='48_grupos_reales',draw_id=0,groups=x['grupos48'],rep_start=i+1,tournament_seeds=fixed[i:i+100]) for i in range(0,2000,100)]+draws
    return jobs

def compare_outputs(frames,baselines,transitions):
    effects=[];conv=[];diffconv=[];extensions=[]
    ids=['escenario','sorteo_id','rep','seed_torneo']
    for name,metrics in [('n04',M4),('n05',M5)]:
        df=frames[name].sort_values(ids).reset_index(drop=True)
        assert len(df)==56000 and not df.duplicated(ids[:3]).any()
        assert (df.groupby(['escenario','sorteo_id']).size().loc['48_redraw_estructural']==60).all()
        old=pd.read_csv(BASE/f'corridas_{name}.csv.gz')
        reference=baselines[name].sort_values(ids).reset_index(drop=True)
        merged=old.merge(reference,on=ids,validate='one_to_one',suffixes=('_old','_reproduced'))
        assert len(merged)==15500
        for metric in metrics:assert np.allclose(merged[metric+'_old'],merged[metric+'_reproduced'],atol=1e-12,rtol=0),metric
        prefix=df[(df.sorteo_id==0)|(df.rep<=15)]
        paired=old.merge(prefix,on=ids,validate='one_to_one',suffixes=('_old','_new'))
        for s,g in paired.groupby('escenario'):
            for m in metrics:
                g=g.copy();g['delta']=g[m+'_new']-g[m+'_old']
                obs=g.delta if s=='48_grupos_reales' else g.groupby('sorteo_id').delta.mean()
                effects.append(dict(notebook=name,escenario=s,metrica=m,media_anterior=g[m+'_old'].mean(),media_mejorada_15=g[m+'_new'].mean(),**intervalo(obs)))
        for count in [15,30,60]:
            sub=df[(df.sorteo_id==0)|(df.rep<=count)]
            summary,differences=resumir(sub,metrics)
            conv.extend(summary.assign(notebook=name,replicas=count).to_dict('records'))
            diffconv.extend(differences.assign(notebook=name,replicas=count).to_dict('records'))
            if count==60:
                atomic(summary,OUT/f'resumen_{name}.csv');atomic(differences,OUT/f'diferencias_{name}.csv')
        for s,g in df[df.sorteo_id>0].groupby('escenario'):
            full=g.groupby('sorteo_id')[metrics].mean()
            for count in [15,30]:
                short=g[g.rep<=count].groupby('sorteo_id')[metrics].mean()
                for m in metrics:extensions.append(dict(notebook=name,escenario=s,metrica=m,comparacion=f'60 menos {count}',**intervalo(full[m]-short[m])))
        atomic(df,OUT/f'corridas_{name}.csv.gz')
    atomic(pd.DataFrame(effects),OUT/'efecto_detector_emparejado.csv')
    atomic(pd.DataFrame(conv),OUT/'convergencia_15_30_60.csv')
    atomic(pd.DataFrame(diffconv),OUT/'diferencias_15_30_60.csv')
    atomic(pd.DataFrame(extensions),OUT/'efecto_ampliacion_emparejado.csv')
    atomic(transitions,OUT/'transiciones_detector.csv.gz')
    atomic(transitions.groupby('escenario')[['nuevos_clasificados','nuevos_eliminados','posiciones_resueltas']].sum().reset_index(),OUT/'transiciones_resumen.csv')
    checks=[]
    for table in ['resumen_n04','diferencias_n04']:
        d=pd.read_csv(OUT/f'{table}.csv')
        if table.startswith('resumen'):d=d[d.escenario=='48_grupos_reales']
        for m,target in [(M4[3],.005),(M4[-1],.003)]:
            for _,r in d[d.metrica==m].iterrows():checks.append(dict(estimando=r.get('escenario',r.get('comparacion')),metrica=m,objetivo=target,semiancho=r.semiancho,cumple=bool(r.semiancho<=target)))
    atomic(pd.DataFrame(checks),OUT/'precision.csv');print(pd.DataFrame(checks).to_string(index=False),flush=True)

def run(workers=6):
    calendar=validate_calendar();design=json.loads((ROOT/'Datos/diseno/ampliacion_60.json').read_text());version=source_hash()
    tasks=[(j,version) for j in make_jobs()];paths=[];start=time.time()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures=[pool.submit(worker,t) for t in tasks]
        for i,f in enumerate(as_completed(futures),1):
            paths.append(f.result())
            if i%50==0:print('Completados',i,'/',len(tasks),'segundos',round(time.time()-start),flush=True)
    accum={key:[] for key in ['n04','n05','base4','base5','transitions']};hashes={}
    for path in sorted(paths):
        obj=json.loads(Path(path).read_text());hashes[Path(path).name]=obj['goals_sha256']
        for key in accum:accum[key].extend(obj[key])
    compare_outputs({k:pd.DataFrame(accum[k]) for k in ['n04','n05']},{'n04':pd.DataFrame(accum['base4']),'n05':pd.DataFrame(accum['base5'])},pd.DataFrame(accum['transitions']))
    (OUT/'manifest.json').write_text(json.dumps(dict(source_sha256=version,host_advantage_elo=100,fixed=2000,draws_per_scenario=300,replicates=60,detector='informativo_v2',torneos=56000,calendario=calendar,base_commit=design['base_commit'],seconds=time.time()-start),indent=2))
    (OUT/'marcadores_sha256.json').write_text(json.dumps(hashes,indent=2))
    # Evitar que coexistan archivos canónicos con dos diseños distintos.
    for name in ['corridas_n04.csv','corridas_n05.csv']:
        old=OUT/name
        if old.exists():old.unlink()
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--workers',type=int,default=6);run(parser.parse_args().workers)
