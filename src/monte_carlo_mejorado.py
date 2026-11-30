"""Mismos marcadores/semillas que el motor base; detector informativo mejorado."""
import numpy as np
from src.monte_carlo import PreparedDraw as PointsDraw
from src.detector_estados import evaluate_group,third_points_bounds,numeric_ranking

class PreparedDraw(PointsDraw):
    def __init__(self,groups,master,blocks=None):
        super().__init__(groups,master,blocks)
        ranks=master.set_index('team_name')['fifa_rank_2026-06-11'].to_dict()
        self.ranks=[tuple(int(ranks[t]) for t in teams) for teams in groups.values()]
    def analyze_goals(self,goals):
        prior=[tuple(tuple(map(int,p)) for p in g[:4]) for g in goals]
        bounds=[third_points_bounds(tuple(0 if a>b else 1 if a==b else 2 for a,b in g)) for g in prior]
        # Los resultados de J3 pendientes nunca entran a los contextos.
        results=[]
        for i,label in enumerate(self.labels):
            known=[];pending=[]
            if self.formato==48:
                for j,other in enumerate(self.labels):
                    if i==j:continue
                    if self.blocks[other]<self.blocks[label]:
                        known.append(numeric_ranking(goals[j],self.ranks[j])[1])
                    else:pending.append(bounds[j])
            results.append(evaluate_group(prior[i],self.ranks[i],self.formato,tuple(known),tuple(pending)))
        return results
    def simulate(self,seed):
        # El motor base conserva exactamente el orden de llamadas Poisson.
        old4,old5,raw=super().simulate(seed)
        flags=self.analyze_goals(raw['goals']);a,b=self.summarize(flags)
        return a,b,dict(**raw,flags=flags,baseline_n04=old4,baseline_n05=old5)

def analizar_torneo(torneo,master,blocks=None):
    """Adaptador para torneos detallados de N03; no vuelve a simular partidos."""
    groups={g:r['equipos'] for g,r in torneo['resultados_grupos'].items()}
    if len(groups)==12 and blocks is None:
        contexts=torneo.get('contextos_jornada3')
        if contexts is None:raise ValueError('Se necesita cronología para el formato 48')
        blocks={g:c['bloque_cierre'] for g,c in contexts.items()}
    prepared=PreparedDraw(groups,master,blocks)
    goals=[[(int(p['goles_a']),int(p['goles_b'])) for p in r['partidos']] for r in torneo['resultados_grupos'].values()]
    flags=prepared.analyze_goals(goals);n04,n05=prepared.summarize(flags)
    return dict(n04=n04,n05=n05,flags=flags,groups=groups)
