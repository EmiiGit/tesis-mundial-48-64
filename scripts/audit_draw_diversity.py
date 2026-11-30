"""Recalcula diversidad y diagnósticos de pares desde los sorteos publicados.
La validación de restricciones y reproducción de los 900 principales vive en validate_draws.py.
Los controles completos y sus semillas también se conservan para reproducibilidad.
"""
import json,itertools
import numpy as np,pandas as pd
from scripts.inputs import ROOT
OUT=ROOT/'Resultados/auditoria_sorteos'
SCENARIOS=['48_redraw_estructural','64_confederaciones','64_elo_puro']
def signatures(g):
    exact=tuple((k,tuple(v)) for k,v in sorted(g.items()))
    labelled=tuple((k,tuple(sorted(v))) for k,v in sorted(g.items()))
    unlabelled=tuple(sorted(tuple(sorted(v)) for v in g.values()))
    return exact,labelled,unlabelled
def summarize(rows):
    sig=[signatures(r['groups']) for r in rows]
    quartet=[set(tuple(sorted(v)) for v in r['groups'].values()) for r in rows]
    pairsets=[set(tuple(sorted(p)) for v in r['groups'].values() for p in itertools.combinations(v,2)) for r in rows]
    ng=len(rows[0]['groups']); npairs=ng*6
    overlap=[]; shared_groups=[]; max_pair=None; maxshared=-1
    for i,j in itertools.combinations(range(len(rows)),2):
        n=len(pairsets[i]&pairsets[j]);overlap.append(n/npairs)
        shared_groups.append(len(quartet[i]&quartet[j]))
        if n>maxshared:maxshared=n;max_pair=[rows[i]['draw_id'],rows[j]['draw_id']]
    teams=sorted(t for v in rows[0]['groups'].values() for t in v)
    counts={p:0 for p in itertools.combinations(teams,2)}
    for ps in pairsets:
        for p in ps:counts[p]+=1
    opponent_counts={t:sum(n>0 and t in p for p,n in counts.items()) for t in teams}
    result=dict(scenario=rows[0]['scenario'],batch=rows[0]['batch'],n=len(rows),unique_seeds=len(set(r['seed'] for r in rows)),unique_exact=len(set(x[0] for x in sig)),unique_labelled_composition=len(set(x[1] for x in sig)),unique_unlabelled_composition=len(set(x[2] for x in sig)),unique_group_quartets=len(set.union(*quartet)),total_group_occurrences=ng*len(rows),mean_shared_groups=float(np.mean(shared_groups)),max_shared_groups=int(max(shared_groups)),mean_pair_overlap=float(np.mean(overlap)),p95_pair_overlap=float(np.quantile(overlap,.95)),max_pair_overlap=float(max(overlap)),most_similar_draw_ids=max_pair,max_pair_frequency=max(counts.values())/len(rows),min_distinct_opponents=min(opponent_counts.values()),median_distinct_opponents=float(np.median(list(opponent_counts.values()))),max_distinct_opponents=max(opponent_counts.values()),mean_acceptance=float(np.mean([r['acceptance'] for r in rows])))
    pd.DataFrame([{'team1':p[0],'team2':p[1],'count':n,'frequency':n/len(rows)} for p,n in counts.items()]).to_csv(OUT/f"pairs_{rows[0]['scenario']}_{rows[0]['batch']}.csv",index=False)
    return result
def matrix(rows,keys):
    lookup={k:i for i,k in enumerate(keys)};a=np.zeros((len(rows),len(keys)))
    for i,r in enumerate(rows):
        for v in r['groups'].values():
            for p in itertools.combinations(sorted(v),2):a[i,lookup[p]]=1
    return a
def compare(a,b,paired=False):
    # Global RMS of differences in pair frequencies. Permutation diagnostic;
    # paired sign flips for identical seeds at two chain lengths.
    rng=np.random.default_rng(2026102899); reps=999
    delta=a.mean(0)-b.mean(0);obs=float(np.mean(delta**2))
    if paired:
        d=a-b; weights=rng.choice([-1.,1.],size=(reps,len(a)))/len(a);sim=weights@d
    else:
        x=np.vstack([a,b]);weights=np.empty((reps,len(x)))
        for j in range(reps):
            idx=rng.permutation(len(x));weights[j,idx[:len(a)]]=1/len(a);weights[j,idx[len(a):]]=-1/len(b)
        sim=weights@x
    stats=np.mean(sim**2,axis=1)
    return {'rms_frequency_difference':float(np.sqrt(obs)),'permutation_p':float((1+np.sum(stats>=obs))/(reps+1)),'permutations':reps,'paired':paired,'reference_rms_95':float(np.sqrt(np.quantile(stats,.95)))}
def main():
    rows=json.loads((OUT/'sorteos_y_controles.json').read_text())
    sums=[];comparisons=[]
    for s in SCENARIOS:
        sets={b:[r for r in rows if r['scenario']==s and r['batch']==b] for b in ['scheduled5000','control5000','control20000']}
        assert len(set(r['seed'] for r in sets['scheduled5000']))==300
        assert not set(r['seed'] for r in sets['scheduled5000'])&set(r['seed'] for r in sets['control5000'])
        for v in sets.values():sums.append(summarize(v))
        teams=sorted(t for v in sets['scheduled5000'][0]['groups'].values() for t in v);keys=list(itertools.combinations(teams,2));m={b:matrix(v,keys) for b,v in sets.items()}
        comparisons.append(dict(scenario=s,comparison='scheduled5000_vs_independent5000',**compare(m['scheduled5000'],m['control5000'])))
        comparisons.append(dict(scenario=s,comparison='paired_control5000_vs_control20000',**compare(m['control5000'],m['control20000'],True)))
    # Holm adjusted diagnostics across six comparisons
    p=np.array([c['permutation_p'] for c in comparisons]);order=np.argsort(p);adj=np.maximum.accumulate(p[order]*np.arange(len(p),0,-1))
    for i,v in zip(order,adj):comparisons[i]['holm_p']=float(min(v,1))
    pd.DataFrame(sums).to_csv(OUT/'summary.csv',index=False)
    pd.DataFrame(comparisons).to_csv(OUT/'comparisons.csv',index=False)

if __name__=='__main__':main()
