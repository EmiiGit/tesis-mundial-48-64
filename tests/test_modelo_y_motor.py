import json
from pathlib import Path
import numpy as np
import pytest
from scripts.inputs import load_inputs,ROOT
from src.monte_carlo import PreparedDraw
from src.modelo_partido import calcular_lambdas_partido,elos_efectivos
from src.simulacion_torneo import simular_formato_48,simular_formato_64
from src.metricas_incentivos import analizar_torneo_incentivos_48,analizar_torneo_incentivos_64
from src.metricas_intergrupal_colusion import analizar_torneo_n05,validar_invariantes_n05
X=load_inputs()
D=json.loads((ROOT/'Datos/diseno/sorteos.json').read_text())
@pytest.mark.parametrize('host',['Canada','Mexico','USA'])
def test_host_symmetry(host):
    a,b=calcular_lambdas_partido(host,'Argentina',X['master48'])
    br,ar=calcular_lambdas_partido('Argentina',host,X['master48'])
    assert (a,b)==(ar,br)
    assert elos_efectivos(host,'Argentina',1500,1700)==(1600,1700)
    assert elos_efectivos('Argentina',host,1700,1500)==(1700,1600)
    assert elos_efectivos(host,'Mexico',1500,1700)==(1500,1700)
    with pytest.raises(ValueError):elos_efectivos(host,'Argentina',1500,1700,0)
@pytest.mark.parametrize('scenario',['real','48_redraw_estructural','64_confederaciones','64_elo_puro'])
@pytest.mark.parametrize('seed',[123,98765,19,20261029])
def test_aggregate_matches_reference(scenario,seed):
    key='master48' if scenario in ('real','48_redraw_estructural') else 'master64_conf' if scenario=='64_confederaciones' else 'master64_elo'
    g=X['grupos48'] if scenario=='real' else next(d['groups'] for d in D if d['scenario']==scenario and d['draw_id']==1)
    n=4*len(g);m=X[key];blocks=X['bloques48'] if n==48 else None
    a,b,_=PreparedDraw(g,m,blocks).simulate(seed)
    t=simular_formato_48(g,np.random.default_rng(seed),m,bloques_cierre=blocks) if n==48 else simular_formato_64(g,np.random.default_rng(seed),m)
    ref=(analizar_torneo_incentivos_48 if n==48 else analizar_torneo_incentivos_64)(t,m,escenario=scenario)['resumen']
    r5=analizar_torneo_n05(t,n,scenario);validar_invariantes_n05(r5,n)
    for actual,expected in [(a,ref),(b,r5['resumen'])]:
        for k,v in actual.items():assert v==pytest.approx(expected[k],abs=1e-12),(scenario,seed,k,v,expected[k])
