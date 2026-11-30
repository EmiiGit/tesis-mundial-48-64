"""Instrument the unchanged MCMC kernels; observe without consuming RNG draws.

128 independent initializations per scenario, 20000 transitions, records every
250 steps. Diagnostic thresholds are fixed in design.json before execution.
This finite collection of probes cannot prove uniformity or irreducibility.
"""
from pathlib import Path
import sys,ast,inspect,json,time
from concurrent.futures import ProcessPoolExecutor,as_completed
import numpy as np
import pandas as pd
from scipy.stats import rankdata,norm,t
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.inputs import load_inputs
from src import simulacion_torneo as st
from src.modelo_partido import obtener_elo
OUT=ROOT/'Resultados/auditoria_convergencia'
NCHAINS=128;STEPS=20000;STRIDE=250
PROBES=['cba1','gap_elo','fraction_gap300','strongest_opponents_elo','initial_pairs_retained']
MARGINS={'cba1':.005,'gap_elo':3.,'fraction_gap300':.02}

def instrument(fn,observe):
    tree=ast.parse(inspect.getsource(fn));definition=tree.body[0]
    loops=[n for n in definition.body if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='_']
    assert len(loops)==1
    loops[0].body.extend(ast.parse('if (_ + 1) % 250 == 0:\n    _observe(_ + 1, asignacion, accepted)').body)
    ns=dict(fn.__globals__);ns['_observe']=observe
    exec(compile(ast.fix_missing_locations(tree),'<observed-mcmc-kernel>','exec'),ns)
    return ns[fn.__name__]

def run_chain(job):
    scenario,chain,seed=job
    path=OUT/'mcmc_chains'/f'{scenario}_{chain:03d}.csv';path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():return str(path)
    x=load_inputs();fmt=48 if scenario=='48' else 64
    suffix='conf' if scenario=='64_conf' else 'elo'
    master=x['master48'] if fmt==48 else x['master64_'+suffix]
    pots=x['bombos48'] if fmt==48 else x['bombos64_'+suffix]
    rng=np.random.default_rng(seed)
    generator=getattr(st,f'_generar_sorteo_valido_inicial_{fmt}')
    _,initial=generator(pots,rng)
    kernel=getattr(st,f'_uniformizar_sorteo_{fmt}_mcmc')
    elo={name:float(obtener_elo(name,master)) for name in master.team_name}
    strongest=max(elo,key=elo.get)
    initial_groups={str(g):list(a.team_name) for g,a in initial.groupby('group')}
    initial_pairs={tuple(sorted((a,b))) for names in initial_groups.values() for i,a in enumerate(names) for b in names[i+1:]}
    rows=[]
    def observe(step,assignment,accepted):
        groups={}
        for (_,g),rec in assignment.items():groups.setdefault(g,[]).append(rec['team_name'])
        pairs=[(a,b) for names in groups.values() for i,a in enumerate(names) for b in names[i+1:]]
        gaps=np.array([abs(elo[a]-elo[b]) for a,b in pairs])
        opp=next(names for names in groups.values() if strongest in names)
        rows.append(dict(scenario=scenario,chain=chain,seed=seed,step=step,
            cba1=float(np.mean(2/(1+10**(-gaps/400))-1)),gap_elo=float(gaps.mean()),
            fraction_gap300=float(np.mean(gaps>=300)),
            strongest_opponents_elo=float(np.mean([elo[n] for n in opp if n!=strongest])),
            initial_pairs_retained=sum(tuple(sorted(p)) in initial_pairs for p in pairs)/len(pairs),
            acceptance=accepted/step if step else 0))
    observe(0,{(int(row.pot),str(row.group)):row._asdict() for row in initial.itertuples(index=False)},0)
    # Prove instrumentation preserves a seeded endpoint and final RNG state.
    if chain==0:
        state=rng.bit_generator.state
        ra=np.random.default_rng();ra.bit_generator.state=state
        rb=np.random.default_rng();rb.bit_generator.state=state
        expected,_=kernel(initial,ra,n_steps=5000)
        observed,_=instrument(kernel,lambda *args:None)(initial,rb,n_steps=5000)
        pd.testing.assert_frame_equal(expected,observed)
        assert ra.bit_generator.state==rb.bit_generator.state
    instrument(kernel,observe)(initial,rng,n_steps=STEPS)
    pd.DataFrame(rows).to_csv(path,index=False)
    return str(path)

def split_rhat(values):
    half=values.shape[1]//2
    a=np.concatenate([values[:,:half],values[:,-half:]],axis=0)
    def basic(z):
        n=z.shape[1];w=np.var(z,axis=1,ddof=1).mean();b=n*np.var(z.mean(axis=1),ddof=1)
        return float(np.sqrt(((n-1)/n*w+b/n)/w)) if w else np.nan
    def rank(z):return norm.ppf((rankdata(z.ravel(),method='average')-.375)/(z.size+.25)).reshape(z.shape)
    return max(basic(rank(a)),basic(rank(np.abs(a-np.median(a)))))

def summarize():
    allrows=pd.concat([pd.read_csv(p) for p in sorted((OUT/'mcmc_chains').glob('*.csv'))],ignore_index=True)
    assert len(allrows)==3*NCHAINS*(STEPS//STRIDE+1)
    allrows.to_csv(OUT/'mcmc_traces.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    checks=[];comparisons=[]
    for scenario,g in allrows.groupby('scenario'):
        for metric in PROBES:
            wide=g.pivot(index='chain',columns='step',values=metric)
            for burn in [1000,2500,5000,10000]:
                values=wide.loc[:,wide.columns>burn].to_numpy()
                checks.append(dict(scenario=scenario,metric=metric,burn_in=burn,rhat_rank_folded=split_rhat(values),
                    lag1_correlation=float(np.mean([np.corrcoef(a[:-1],a[1:])[0,1] for a in values]))))
            for start,end in [(2500,5000),(5000,10000),(5000,20000),(10000,20000)]:
                delta=wide[end]-wide[start];half=t.ppf(.975,NCHAINS-1)*delta.std(ddof=1)/np.sqrt(NCHAINS)
                margin=MARGINS.get(metric,np.nan)
                comparisons.append(dict(scenario=scenario,metric=metric,start=start,end=end,mean_delta=delta.mean(),
                    ci_low=delta.mean()-half,ci_high=delta.mean()+half,margin=margin,
                    interval_inside_margin=bool(abs(delta.mean())+half<=margin) if np.isfinite(margin) else None))
    pd.DataFrame(checks).to_csv(OUT/'mcmc_rhat.csv',index=False)
    pd.DataFrame(comparisons).to_csv(OUT/'mcmc_length_comparisons.csv',index=False)
    print(pd.DataFrame(checks).query('burn_in==5000').to_string(index=False))
    print(pd.DataFrame(comparisons).query('start==5000 and end==20000 and margin==margin').to_string(index=False))

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    sequences=np.random.SeedSequence(2026101811).spawn(3*NCHAINS)
    jobs=[(scenario,i,int(sequences[k*NCHAINS+i].generate_state(1)[0])) for k,scenario in enumerate(['48','64_conf','64_elo']) for i in range(NCHAINS)]
    (OUT/'mcmc_design.json').write_text(json.dumps(dict(chains_per_scenario=NCHAINS,steps=STEPS,record_every=STRIDE,
        metrics=PROBES,equivalence_margins=MARGINS,rhat_screen=1.01,seeds=jobs,
        note='Fresh finite diagnostics, not proof of uniform sampling; initialization uses original valid-state generator.'),indent=2)+'\n')
    start=time.monotonic()
    with ProcessPoolExecutor(max_workers=8) as p:
        futures=[p.submit(run_chain,j) for j in jobs]
        for n,f in enumerate(as_completed(futures),1):
            f.result()
            if n%16==0:print(f'{n}/{len(jobs)} chains complete, {time.monotonic()-start:.1f}s',flush=True)
    summarize()

if __name__=='__main__':main()

