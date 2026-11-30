from itertools import product
import json
import numpy as np,pandas as pd,pytest
from scripts.inputs import load_inputs,ROOT
from src.detector_estados import group_scenarios,numeric_ranking,evaluate_group,third_points_bounds,FIXTURE
from src.monte_carlo_mejorado import PreparedDraw
from src.monte_carlo import grupo_metricas
from src.simulacion_grupos import simular_grupo
X=load_inputs()

def test_known_score_order_matches_n02():
    teams=X['grupos48']['J'];master=X['master48'];r=master.set_index('team_name')['fifa_rank_2026-06-11'];ranks=tuple(int(r[t]) for t in teams)
    rng=np.random.default_rng(923)
    for k in range(40):
        goals=[tuple(map(int,row)) for row in rng.integers(0,5,(6,2))]
        fixed=[dict(jornada=m//2+1,equipo_a=teams[a],equipo_b=teams[b],goles_a=ga,goles_b=gb) for m,((a,b),(ga,gb)) in enumerate(zip(FIXTURE,goals))]
        detailed=simular_grupo(teams,df_master_teams=master,resultados_fijos=fixed)
        order,key=numeric_ranking(goals,ranks)
        assert [teams[i] for i in order]==detailed['tabla_final'].sort_values('posicion').equipo.tolist()

def test_envelope_contains_all_bounded_completions():
    rng=np.random.default_rng(817);ranks=(4,1,3,2)
    # 25 historias × 625 marcadores J3; extremos adicionales sin tope de goles.
    for k in range(25):
        prior=tuple(tuple(map(int,row)) for row in rng.integers(0,5,(4,2)))
        scenarios=group_scenarios(prior,ranks)
        for values in product(range(5),repeat=4):
            future=(values[:2],values[2:]);codes=[0 if a>b else 1 if a==b else 2 for a,b in future];idx=3*codes[0]+codes[1]
            order,_=numeric_ranking(prior+future,ranks)
            for i in range(4):assert order.index(i)+1 in scenarios[idx][0][i]
        for future in [((10000,0),(0,10000)),((10000,10000),(9999,10000)),((1,0),(10000,9999))]:
            codes=[0 if a>b else 1 if a==b else 2 for a,b in future];order,_=numeric_ranking(prior+future,ranks)
            for i in range(4):assert order.index(i)+1 in scenarios[3*codes[0]+codes[1]][0][i]

def test_observed_cases_fixed():
    df=pd.read_csv(ROOT/'Datos/processed/resultados_fase_grupos_mundial_2026.csv');goals=[]
    for label,teams in X['grupos48'].items():
        rows=[]
        for a,b in FIXTURE:
            row=df[(df.group==label)&(((df.team_a==teams[a])&(df.team_b==teams[b]))|((df.team_a==teams[b])&(df.team_b==teams[a])))].iloc[0]
            rows.append((int(row.goals_a),int(row.goals_b)) if row.team_a==teams[a] else (int(row.goals_b),int(row.goals_a)))
        goals.append(rows)
    p=PreparedDraw(X['grupos48'],X['master48'],X['bloques48']);flags=p.analyze_goals(goals)
    for group,team in [('J','Jordan'),('L','Panama')]:
        i=p.labels.index(group);j=p.groups[group].index(team);assert flags[i]['eliminated'][j]
    i=p.labels.index('J');j=p.groups['J'].index('Argentina');assert flags[i]['classified'][j] and not flags[i]['position'][j]

def test_pending_groups_tighten_third_bounds():
    prior=((0,0),(0,0),(0,0),(0,0));r=(1,2,3,4)
    # Seis terceros garantizados por encima y cinco que nunca alcanzan al candidato:
    # deben excluirse del conteo de amenazas, no tratarse como once desconocidos.
    assert third_points_bounds((1,1,1,1))==(2,3)
    a=evaluate_group(prior,r,48,(),tuple([(6,6)]*6+[(0,0)]*5))
    b=evaluate_group(prior,r,48,(),tuple([(0,9)]*11))
    assert np.any(a['q']&~b['q'])

def test_no_future_j3_leak_and_monotonic_certificates():
    p=PreparedDraw(X['grupos48'],X['master48'],X['bloques48']);target=min(p.labels,key=lambda g:p.blocks[g]);i=p.labels.index(target)
    for seed in [101,202,303,404]:
        a,b,raw=p.simulate(seed);goals=[[tuple(z) for z in group] for group in raw['goals']]
        for j,g in enumerate(p.labels):
            if p.blocks[g]>=p.blocks[target]:goals[j][4:]=[(999,0),(0,999)]
        changed=p.analyze_goals(goals)
        for key in ['classified','eliminated','q','e','dep','position']:assert np.array_equal(changed[i][key],raw['flags'][i][key])
        third=[sorted(pts,reverse=True)[2] for pts in raw['final']]
        for j,g in enumerate(p.labels):
            prev=tuple(sorted(third[k] for k,h in enumerate(p.labels) if p.blocks[h]<p.blocks[g]))
            old=grupo_metricas(raw['pre'][j],48,prev);new=raw['flags'][j]
            assert np.all(~old['classified']|new['classified']) and np.all(~old['eliminated']|new['eliminated'])

@pytest.mark.parametrize('scenario',['48_redraw_estructural','64_confederaciones','64_elo_puro'])
def test_detailed_tournament_adapter(scenario):
    from src.monte_carlo_mejorado import analizar_torneo
    from src.simulacion_torneo import simular_formato_48,simular_formato_64
    from scripts.run_validated_analysis import master_key
    draws=json.loads((ROOT/'Datos/diseno/sorteos_60.json').read_text())
    draw=next(d for d in draws if d['scenario']==scenario);g=draw['groups'];m=X[master_key(scenario)]
    p=PreparedDraw(g,m,X['bloques48'] if len(g)==12 else None)
    for seed in [917,1001]:
        fast4,fast5,_=p.simulate(seed)
        t=simular_formato_48(g,np.random.default_rng(seed),m,bloques_cierre=X['bloques48']) if len(g)==12 else simular_formato_64(g,np.random.default_rng(seed),m)
        result=analizar_torneo(t,m)
        for fast,slow in [(fast4,result['n04']),(fast5,result['n05'])]:
            for key,value in fast.items():assert value==pytest.approx(slow[key],abs=1e-12)
        if len(g)==16:assert fast5['tasa_equipos_dependencia_intergrupal']==0 and fast5['tasa_partidos_con_dependencia_intergrupal']==0

def test_extension_keeps_groups_and_first_fifteen():
    old=json.loads((ROOT/'Datos/diseno/sorteos.json').read_text());new=json.loads((ROOT/'Datos/diseno/sorteos_60.json').read_text())
    seeds=list(json.loads((ROOT/'Datos/diseno/semillas_48_real.json').read_text()))
    for a,b in zip(old,new):
        assert a['groups']==b['groups'] and a['seed']==b['seed']
        assert b['tournament_seeds'][:15]==a['tournament_seeds']
        assert len(b['tournament_seeds'])==60
        seeds+=b['tournament_seeds']
    assert len(seeds)==len(set(seeds))==56000

def test_calendar_all_j2_known_before_j3():
    from scripts.run_refined_analysis import validate_calendar
    assert validate_calendar()['separacion_horas']==17
