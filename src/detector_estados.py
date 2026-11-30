"""Detector informativo de N04/N05, sin fijar marcadores futuros.

Los goles futuros se expresan como funciones afines de enteros no negativos:
W: (t+d+1,t), D: (t,t), L: (t,t+d+1). No hay límite artificial de goles.
Se enumeran particiones compatibles con comparaciones H2H (PTS,DG,GF),
reaplicando a subconjuntos según N02, luego DG/GF generales y ranking FIFA.
Las comparaciones ambiguas se mantienen abiertas. Las restricciones de pares
pueden sobreaproximar órdenes conjuntamente factibles: se certifica, no se
pretende un solver exacto de todos los marcadores enteros.
"""
from functools import lru_cache
from itertools import product,permutations
import numpy as np

FIXTURE=((0,1),(2,3),(0,2),(1,3),(0,3),(1,2))
J3=((0,3),(1,2))
OUTCOMES=((3,0),(1,1),(0,3))
ZERO=(0,0,0,0,0)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def const(x):return (int(x),0,0,0,0)

@lru_cache(maxsize=50000)
def signs(criteria,active=(1,1,1,1)):
    """Signos posibles de comparación lexicográfica: -1/0/+1, cotas seguras."""
    if not criteria:return frozenset([0])
    expr=criteria[0];c=expr[0];coeff=[v*a for v,a in zip(expr[1:],active)]
    if not any(coeff):
        return frozenset([1 if c>0 else -1]) if c else signs(criteria[1:],active)
    pos=any(v>0 for v in coeff);neg=any(v<0 for v in coeff)
    if not neg and c>0:return frozenset([1])
    if not pos and c<0:return frozenset([-1])
    if c==0 and not(pos and neg):
        remaining=tuple(a if v==0 else 0 for a,v in zip(active,coeff))
        return frozenset([1 if pos else -1])|signs(criteria[1:],remaining)
    # Cruce de signo: ambos órdenes son posibles. Incluir igualdad es seguro,
    # aunque su factibilidad entera conjunta podría requerir más restricciones.
    return frozenset([-1,0,1])

@lru_cache(maxsize=16)
def ordered_partitions(teams):
    if not teams:return ((),)
    first,*rest=teams;answer=set()
    for partition in ordered_partitions(tuple(rest)):
        for i in range(len(partition)+1):answer.add(partition[:i]+((first,),)+partition[i:])
        for i,b in enumerate(partition):answer.add(partition[:i]+(tuple(sorted((first,)+b)),)+partition[i+1:])
    return tuple(sorted(answer))

def symbolic_scores(prior,outcomes):
    goals=[(const(a),const(b)) for a,b in prior]
    for m,outcome in enumerate(outcomes):
        t=[0]*5;t[1+2*m]=1;win=t.copy();win[0]=1;win[2+2*m]=1
        goals.append((tuple(win),tuple(t)) if outcome==0 else (tuple(t),tuple(t)) if outcome==1 else (tuple(t),tuple(win)))
    return tuple(goals)

def metrics(goals,outcomes,teams):
    pts={i:0 for i in teams};gf={i:ZERO for i in teams};dg={i:ZERO for i in teams}
    for m,(a,b) in enumerate(FIXTURE):
        if a not in pts or b not in pts:continue
        ga,gb=goals[m]
        pa,pb=outcomes[m];pts[a]+=pa;pts[b]+=pb
        gf[a]=add(gf[a],ga);gf[b]=add(gf[b],gb)
        dg[a]=add(dg[a],sub(ga,gb));dg[b]=add(dg[b],sub(gb,ga))
    return {i:(const(pts[i]),dg[i],gf[i]) for i in teams}

def possible_orders(goals,outcomes,ranks):
    total=metrics(goals,outcomes,(0,1,2,3))
    def compare(keys,a,b):return signs(tuple(sub(x,y) for x,y in zip(keys[a],keys[b])))
    @lru_cache(None)
    def resolve(teams):
        if len(teams)==1:return (teams,)
        keys=metrics(goals,outcomes,teams);comparisons={(a,b):compare(keys,a,b) for a,b in permutations(teams,2)}
        orders=set()
        for partition in ordered_partitions(teams):
            block={team:i for i,g in enumerate(partition) for team in g}
            if not all((0 if block[a]==block[b] else 1 if block[a]<block[b] else -1) in comparisons[a,b] for a,b in permutations(teams,2)):continue
            if len(partition)==1:
                fallback={i:(total[i][1],total[i][2],const(-ranks[i])) for i in teams}
                for order in permutations(teams):
                    if all(1 in compare(fallback,a,b) for j,a in enumerate(order) for b in order[j+1:]):orders.add(order)
            else:
                for pieces in product(*(resolve(g) for g in partition)):orders.add(tuple(i for p in pieces for i in p))
        if not orders:raise AssertionError('Envolvente de desempates vacía')
        return tuple(sorted(orders))
    points=[total[i][0][0] for i in range(4)]
    groups=[tuple(i for i in range(4) if points[i]==p) for p in sorted(set(points),reverse=True)]
    orders=tuple(tuple(i for p in pieces for i in p) for pieces in product(*(resolve(g) for g in groups)))
    return orders,total

@lru_cache(maxsize=6000)
def group_scenarios(prior,ranks):
    """Nueve escenarios: posiciones posibles y claves simbólicas finales."""
    old=[OUTCOMES[0] if a>b else OUTCOMES[1] if a==b else OUTCOMES[2] for a,b in prior]
    rows=[]
    for outcome in product(range(3),repeat=2):
        goals=symbolic_scores(prior,outcome);pts=tuple(old+[OUTCOMES[k] for k in outcome])
        orders,total=possible_orders(goals,pts,ranks)
        positions=tuple(tuple(sorted({order.index(i)+1 for order in orders})) for i in range(4))
        keys=tuple((total[i][0],total[i][1],total[i][2],const(-ranks[i])) for i in range(4))
        rows.append((positions,keys))
    return tuple(rows)

@lru_cache(maxsize=4096)
def third_points_bounds(prior_outcomes):
    pts=[0]*4
    for (a,b),outcome in zip(FIXTURE[:4],prior_outcomes):
        pa,pb=OUTCOMES[outcome];pts[a]+=pa;pts[b]+=pb
    thirds=[]
    for r,s in product(OUTCOMES,repeat=2):
        p=pts.copy()
        for (a,b),(pa,pb) in zip(J3,(r,s)):p[a]+=pa;p[b]+=pb
        thirds.append(sorted(p,reverse=True)[2])
    return min(thirds),max(thirds)

def numeric_ranking(goals,ranks):
    """Clasificación final numérica equivalente a N02, usada sólo tras el cierre."""
    pts=[0]*4;dg=[0]*4;gf=[0]*4
    for (a,b),(ga,gb) in zip(FIXTURE,goals):
        pa,pb=OUTCOMES[0] if ga>gb else OUTCOMES[1] if ga==gb else OUTCOMES[2]
        pts[a]+=pa;pts[b]+=pb;dg[a]+=ga-gb;dg[b]+=gb-ga;gf[a]+=ga;gf[b]+=gb
    def resolve(teams):
        if len(teams)<2:return teams
        h={i:[0,0,0] for i in teams}
        for (a,b),(ga,gb) in zip(FIXTURE,goals):
            if a not in h or b not in h:continue
            pa,pb=OUTCOMES[0] if ga>gb else OUTCOMES[1] if ga==gb else OUTCOMES[2]
            h[a][0]+=pa;h[b][0]+=pb;h[a][1]+=ga-gb;h[b][1]+=gb-ga;h[a][2]+=ga;h[b][2]+=gb
        values=sorted(set(tuple(v) for v in h.values()),reverse=True)
        if len(values)==1:return sorted(teams,key=lambda i:(dg[i],gf[i],-ranks[i]),reverse=True)
        return [i for v in values for i in resolve([j for j in teams if tuple(h[j])==v])]
    order=tuple(i for p in sorted(set(pts),reverse=True) for i in resolve([j for j in range(4) if pts[j]==p]))
    third=order[2];return order,(pts[third],dg[third],gf[third],-ranks[third])

def summarize_flags(positions,q,e,dep):
    q=np.asarray(q,bool);e=np.asarray(e,bool);dep=np.asarray(dep,bool)
    classified=q.all(0);eliminated=e.all(0);stake=classified|eliminated
    assert not np.any(classified&eliminated)
    position=np.array([len({p for row in positions for p in row[i]})>1 for i in range(4)])
    n=np.array([int(stake[a])+int(stake[b]) for a,b in J3])
    qm=q.reshape(3,3,4);strict=[];robust=[];fractions=[]
    for m,(a,b) in enumerate(J3):
        qa=qm[:,:,a] if m==0 else qm[:,:,a].T;qb=qm[:,:,b] if m==0 else qm[:,:,b].T
        good=qa&qb&(~qa).any(0)[None,:]&(~qb).any(0)[None,:]
        strict.append(good.any());robust.append(good.all(1).any());fractions.append(good.any(0).mean())
    dt=dep.any(0)
    return dict(classified=classified,eliminated=eliminated,stake=stake,position=position,weak=n==1,strong=n==2,
      depteams=dt,depfraction=dep.mean(0),deppart=np.array([dt[a] or dt[b] for a,b in J3]),
      strict=np.array(strict),robust=np.array(robust),contextfraction=np.array(fractions),q=q,e=e,dep=dep)

def evaluate_group(prior,ranks,formato,known_thirds=(),pending_bounds=()):
    scenarios=group_scenarios(tuple(prior),tuple(ranks));q=[];e=[];dep=[];positions=[]
    if formato==48 and len(known_thirds)+len(pending_bounds)!=11:raise ValueError('Se requieren los otros once grupos')
    for pos,keys in scenarios:
        qr=[];er=[];dr=[];positions.append(pos)
        for i,poss in enumerate(pos):
            outcomes=set();external=False
            if any(p<=2 for p in poss):outcomes.add('Q')
            if any(p>=4 for p in poss):outcomes.add('E')
            if formato==64:
                if any(p>=3 for p in poss):outcomes.add('E')
            elif 3 in poss:
                kl=ku=0;key=keys[i];points=key[0][0]
                for other in known_thirds:
                    s=signs(tuple(sub(const(v),expr) for v,expr in zip(other,key)))
                    kl+=s==frozenset([1]);ku+=1 in s
                lower=sum(lo>points for lo,hi in pending_bounds)
                upper=sum(hi>=points for lo,hi in pending_bounds)
                if ku+upper<=7:outcomes.add('Q')
                elif kl+lower>=8:outcomes.add('E')
                else:
                    outcomes.update(['Q','E'])
                    # Puede cruzar el umbral con cambios externos manteniendo
                    # algún conteo compatible de terceros ya finalizados.
                    external=max(kl,8-upper)<=min(ku,7-lower)
            qr.append(outcomes=={'Q'});er.append(outcomes=={'E'});dr.append(external)
        q.append(qr);e.append(er);dep.append(dr)
    return summarize_flags(positions,q,e,dep)
