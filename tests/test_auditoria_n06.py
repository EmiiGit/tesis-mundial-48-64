import hashlib,json
import numpy as np
import pandas as pd
from scripts.audit_n06 import independent_pairs,OUT
from scripts.inputs import ROOT

def pairs(teams,ratings):
    return independent_pairs({'A':teams},pd.DataFrame({'team_name':teams,'elo_rating_2026-06-10':ratings}))

def test_published_example_and_symmetry():
    teams=['Napoli','Real Madrid','Braga','Union Berlin'];elo=[1911,1917,1677,1757]
    a=pairs(teams,elo);b=pairs(teams[::-1],elo[::-1])
    assert round(a.cb_efectivo.mean(),3)==.379
    assert np.isclose(a.cb_efectivo.mean(),b.cb_efectivo.mean())
    assert pairs(teams,[1500]*4).cb_efectivo.eq(0).all()

def test_host_rule_in_both_directions_and_host_pair():
    a=pairs(['Canada','Mexico','USA','Other'],[1400,1400,1400,1500])
    assert a.cb_efectivo.eq(0).all() # three hosts equal; each catches stronger visitor
    assert (a.gap_base==100).sum()==3
    b=pairs(['Other','USA','Mexico','Canada'],[1500,1400,1400,1400])
    assert b.cb_efectivo.eq(0).all()
    c=pairs(['Canada','Other'],[1500,1400])
    assert c.gap_efectivo.iloc[0]==200 and c.cb_efectivo.iloc[0]>c.cb_base.iloc[0]

def test_audit_integrity_and_decomposition():
    manifest=json.loads((OUT/'manifest.json').read_text())
    for path,sha in manifest['entradas_sha256'].items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==sha, f"Entrada distinta de la auditada: {path}"
    v=pd.read_csv(OUT/'validacion_900.csv')
    assert len(v)==900 and not v.duplicated(['escenario','sorteo_id']).any()
    assert v.n_partidos.sum()==79200
    assert v.error_max_partido.max()<1e-12
    d=pd.read_csv(OUT/'diagnosticos_por_sorteo.csv').set_index(['escenario','sorteo_id'])
    bins=pd.read_csv(OUT/'distribucion_gaps_por_sorteo.csv').groupby(['escenario','sorteo_id']).sum(numeric_only=True)
    assert np.allclose(bins.proporcion,1)
    assert np.allclose(bins.contribucion_gap,d.media_gap_elo_base)
    assert np.allclose(bins.contribucion_cb_base,d.cba1_elo_base)
    z=pd.read_csv(OUT/'descomposicion_cb.csv')
    assert np.allclose(z.diferencia_cb_efectivo,z.diferencia_cb_base+z.diferencia_ajuste_anfitriones)
