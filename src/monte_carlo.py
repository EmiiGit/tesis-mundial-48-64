"""Motor agregado equivalente para la métrica conservadora por puntos de N04/N05.

No sustituye el motor detallado FIFA de N02/N03. Para estas métricas bastan
los puntos pre-J3 y los puntos del tercero de cada grupo previo: si hay empate,
el tercero tiene los mismos puntos cualquiera sea el desempate. Se conserva
el orden de extracciones Poisson del motor detallado y se verifica equivalencia.
"""
from functools import lru_cache
from itertools import product
import numpy as np
from src.modelo_partido import calcular_lambdas_partido, elos_efectivos, elo_expected_score

FIXTURE=((0,1),(2,3),(0,2),(1,3),(0,3),(1,2))
J3=((0,3),(1,2))
REPARTO=((3,0),(1,1),(0,3))

@lru_cache(maxsize=4096)
def cotas(points):
    finals=[]
    for r,s in product(REPARTO,repeat=2):
        p=list(points)
        for (a,b),(pa,pb) in zip(J3,(r,s)):p[a]+=pa;p[b]+=pb
        finals.append(p)
    f=np.asarray(finals,dtype=int)
    better=1+(f[:,None,:]>f[:,:,None]).sum(2)
    worse=(f[:,None,:]>=f[:,:,None]).sum(2)
    return f,better,worse

@lru_cache(maxsize=100000)
def grupo_metricas(points,formato,prev=()):
    """Flags de equipos y partidos; idénticos a las cotas canónicas por puntos."""
    f,lo,hi=cotas(tuple(points));best=lo.min(0);worst=hi.max(0)
    q=hi<=2;e=lo>2;dep=np.zeros_like(q)
    classified=worst<=2; eliminated=best>2
    if formato==48:
        previous=np.asarray(prev);future=11-len(prev)
        if not 0<=future<=11:raise ValueError('Contexto cronológico inválido')
        third=(lo<=3)&(hi>=3)
        sup=(previous[None,None,:]>f[:,:,None]).sum(2)
        equal=(previous[None,None,:]==f[:,:,None]).sum(2)
        third_q=sup+equal+future<=7
        third_e=sup>=8
        can_q=(lo<=2)|(third&~third_e)
        can_e=(hi>=4)|(third&~third_q)
        q=can_q&~can_e;e=can_e&~can_q
        dep=third&~third_q&~third_e&(future>0)
        classified=classified.copy();eliminated=np.zeros(4,dtype=bool)
        for i in range(4):
            p3=f[third[:,i],i]
            minimum=int(p3.min()) if len(p3) else points[i]
            maximum=int(p3.max()) if len(p3) else points[i]+3
            third_guaranteed=worst[i]<=3 and int((previous>=minimum).sum())+future<=7
            third_impossible=not len(p3) or int((previous>maximum).sum())>=8
            classified[i]|=third_guaranteed
            eliminated[i]=best[i]>3 or (best[i]>2 and third_impossible)
    elif formato!=64:raise ValueError('Formato no soportado')
    strict=[];robust=[];fractions=[]
    qm=q.reshape(3,3,4)
    for m,(a,b) in enumerate(J3):
        qa=qm[:,:,a] if m==0 else qm[:,:,a].T
        qb=qm[:,:,b] if m==0 else qm[:,:,b].T
        good=qa&qb&(~qa).any(0)[None,:]&(~qb).any(0)[None,:]
        strict.append(bool(good.any()))
        robust.append(bool(good.all(1).any()))
        fractions.append(float(good.any(0).mean()))
    stake=classified|eliminated
    nstake=np.array([int(stake[a])+int(stake[b]) for a,b in J3])
    depteams=dep.any(0)
    return dict(classified=classified,eliminated=eliminated,stake=stake,
                position=best!=worst,weak=nstake==1,strong=nstake==2,
                depteams=depteams,depfraction=dep.mean(0),
                deppart=np.array([depteams[a] or depteams[b] for a,b in J3]),
                strict=np.array(strict),robust=np.array(robust),
                contextfraction=np.array(fractions),q=q,e=e,dep=dep)

class PreparedDraw:
    def __init__(self,groups,master,blocks=None):
        self.groups=groups;self.labels=list(groups);self.formato=4*len(groups)
        if self.formato not in (48,64):raise ValueError('Número de grupos inválido')
        self.blocks=({g:i for i,block in enumerate(blocks) for g in block}
                     if isinstance(blocks,list) else blocks)
        self.lambdas=[];self.weights=[]
        elo=master.set_index('team_name')['elo_rating_2026-06-10'].to_dict()
        for teams in groups.values():
            self.lambdas.append([calcular_lambdas_partido(teams[a],teams[b],master) for a,b in FIXTURE])
            w=np.zeros(4)
            for a,b in J3:
                ea,eb=elos_efectivos(teams[a],teams[b],elo[teams[a]],elo[teams[b]])
                w[a]=elo_expected_score(ea,eb);w[b]=1-w[a]
            self.weights.append(w)
        self.weights=np.asarray(self.weights)
    def simulate(self,seed):
        rng=np.random.default_rng(seed);pre=[];final=[];all_goals=[]
        for lambdas in self.lambdas:
            pts=np.zeros(4,dtype=int);goals=[]
            for m,((a,b),(la,lb)) in enumerate(zip(FIXTURE,lambdas)):
                ga=int(rng.poisson(la));gb=int(rng.poisson(lb));goals.append((ga,gb))
                pa,pb=(3,0) if ga>gb else (0,3) if ga<gb else (1,1)
                pts[a]+=pa;pts[b]+=pb
                if m==3:pre.append(tuple(map(int,pts)))
            final.append(tuple(map(int,pts)));all_goals.append(goals)
        third=[sorted(p,reverse=True)[2] for p in final]
        results=[]
        for i,label in enumerate(self.labels):
            prev=tuple(sorted(third[j] for j,g in enumerate(self.labels)
                              if self.blocks[g]<self.blocks[label])) if self.formato==48 else ()
            results.append(grupo_metricas(pre[i],self.formato,prev))
        a,b=self.summarize(results)
        return a,b,{'pre':pre,'final':final,'goals':all_goals}
    def summarize(self,results):
        get=lambda k:np.concatenate([r[k] for r in results])
        q=get('classified');e=get('eliminated');s=get('stake');weak=get('weak');strong=get('strong')
        n=self.formato;nm=n//2;nq=int(q.sum());ns=int(s.sum());weighted=s*self.weights.ravel()
        pos=q&get('position');nc=int(pos.sum())
        a=dict(n_equipos_j3=n,n_partidos_j3=nm,n_equipos_stakeless=ns,
            n_equipos_ya_clasificados=nq,n_equipos_ya_eliminados=int(e.sum()),
            n_equipos_competitivos=int((~s).sum()),tasa_equipos_stakeless=float(s.mean()),
            tasa_equipos_ya_clasificados=float(q.mean()),tasa_equipos_ya_eliminados=float(e.mean()),
            weighted_stakeless_equipo=float(weighted.mean()),suma_weighted_stakeless_equipo=float(weighted.sum()),
            media_W_entre_equipos_stakeless=float(weighted.sum()/ns) if ns else 0.,
            n_partidos_competitivos=int((~(weak|strong)).sum()),
            n_partidos_debilmente_stakeless=int(weak.sum()),n_partidos_fuertemente_stakeless=int(strong.sum()),
            tasa_partidos_stakeless=float((weak|strong).mean()),
            tasa_partidos_debilmente_stakeless=float(weak.mean()),tasa_partidos_fuertemente_stakeless=float(strong.mean()),
            tasa_clasificados_con_posicion_en_juego_sobre_total=nc/n,
            tasa_clasificados_con_posicion_en_juego_condicional=nc/nq if nq else 0.)
        dt=get('depteams');dp=get('deppart');c=get('strict');r=get('robust')
        b=dict(n_equipos_j3=n,n_partidos_j3=nm,n_equipos_dependencia_intergrupal=int(dt.sum()),
            tasa_equipos_dependencia_intergrupal=float(dt.mean()),
            media_fraccion_escenarios_dependencia_intergrupal=float(get('depfraction').mean()),
            n_partidos_con_dependencia_intergrupal=int(dp.sum()),tasa_partidos_con_dependencia_intergrupal=float(dp.mean()),
            n_partidos_colusion_condicional_estricta=int(c.sum()),tasa_partidos_colusion_condicional_estricta=float(c.mean()),
            n_partidos_colusion_robusta_ex_ante=int(r.sum()),tasa_partidos_colusion_robusta_ex_ante=float(r.mean()),
            media_fraccion_contextos_otro_partido_con_colusion=float(get('contextfraction').mean()))
        assert np.all(~r|c)
        if n==64:assert not dt.any() and not dp.any()
        return a,b
