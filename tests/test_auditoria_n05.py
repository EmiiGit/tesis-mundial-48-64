"""Pruebas independientes de los argumentos y testigos documentados en N05."""
import json
from itertools import product
import numpy as np
from scripts.inputs import ROOT,load_inputs
from scripts.audit_n05_precision import robust_points_exhaustive
from src.detector_estados import evaluate_group,numeric_ranking

def test_robust64_necessary_conditions_impossible():
    assert robust_points_exhaustive()['candidatos_necesarios']==0

def test_detector64_not_hardcoded_zero_conditional():
    conditional=0
    for outcomes in product([(1,0),(0,0),(0,1)],repeat=4):
        f=evaluate_group(outcomes,(1,2,3,4),64)
        assert not f['robust'].any()
        assert not f['dep'].any()
        conditional+=int(f['strict'].sum())
    assert conditional>0

def test_saved_external_witnesses_change_only_pending_groups():
    x=load_inputs();master=x['master48'].set_index('team_name')
    draws={d['draw_id']:d for d in json.loads((ROOT/'Datos/diseno/sorteos_60.json').read_text()) if d['scenario']=='48_redraw_estructural'}
    from src.monte_carlo_mejorado import PreparedDraw
    witnesses=json.loads((ROOT/'Resultados/auditoria_n05/dependencia_testigos.json').read_text())
    assert witnesses
    for w in witnesses:
        groups=draws[w['sorteo']]['groups'];p=PreparedDraw(groups,x['master48'],x['bloques48'])
        ranks={g:tuple(int(master.loc[t,'fifa_rank_2026-06-11']) for t in ts) for g,ts in groups.items()}
        own=w['grupo'];prior=w['j1_j2'];own_goals=prior[own]+w['j3_propia']
        order,key=numeric_ranking(own_goals,ranks[own]);assert groups[own][order[2]]==w['equipo']
        counts=[]
        for suffix in ['clasifica','elimina']:
            pending=w['j3_externas_'+suffix];known=w['j3_ya_conocidas']
            assert set(pending).isdisjoint(known)
            assert set(pending)|set(known)==set(groups)-{own}
            assert all(p.blocks[g]>=p.blocks[own] for g in pending)
            assert all(p.blocks[g]<p.blocks[own] for g in known)
            other={**known,**pending}
            count=sum(numeric_ranking(prior[g]+fut,ranks[g])[1]>key for g,fut in other.items())
            assert count==w['terceros_superiores_'+suffix];counts.append(count)
        assert counts[0]<=7 and counts[1]>=8
