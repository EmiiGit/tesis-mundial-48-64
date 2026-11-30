"""Regresiones de la promoción de brecha efectiva a métrica principal."""
import json
import hashlib
import numpy as np
import pandas as pd
from scipy.stats import ttest_ind
from scripts.inputs import ROOT
from scripts.run_validated_analysis import M6, parity
from src.metricas_paridad import analizar_grupos_paridad, metricas_paridad_partido

OUT=ROOT/'Resultados/actuales'
AUD=ROOT/'Resultados/auditoria_n06'

def test_same_effective_ratings_in_both_engines():
    teams=['Canada','Mexico','USA','Other']
    master=pd.DataFrame({'team_name':teams,'elo_rating_2026-06-10':[1400,1400,1400,1500]})
    fast=parity({'A':teams},master)
    pair=metricas_paridad_partido('Canada','Other',master)
    assert pair['gap_elo_efectivo']==0 and pair['gap_elo_base']==100
    for row in [fast]:
        assert row['media_gap_elo_efectivo']==0
        assert row['media_gap_elo_base']==50
        assert row['cba1_elo_efectivo']==0
    draw=json.loads((ROOT/'Datos/diseno/sorteos_60.json').read_text())[0]
    master=pd.read_csv(ROOT/'Datos/processed/equipos_master_tesis.csv')
    detailed=analizar_grupos_paridad(draw['groups'],master,formato=48,escenario=draw['scenario'])['resumen']
    fast=parity(draw['groups'],master)
    for m in M6+['media_gap_elo_base']:assert np.isclose(detailed[m],fast[m],atol=1e-12,rtol=0)
    assert M6==['cba1_elo_efectivo','media_gap_elo_efectivo']

def test_official_draws_precision_and_welch():
    a=pd.read_csv(AUD/'diagnosticos_por_sorteo.csv').set_index(['escenario','sorteo_id'])
    d=pd.read_csv(OUT/'corridas_n06.csv').set_index(['escenario','sorteo_id'])
    assert len(d)==900 and d.index.is_unique and d.groupby(level=0).size().eq(300).all()
    for m in M6+['media_gap_elo_base']:assert np.allclose(d[m],a.loc[d.index,m],rtol=0,atol=1e-12)
    means=d.groupby(level=0).media_gap_elo_efectivo.mean()
    assert np.allclose(means.loc[['48_redraw_estructural','64_confederaciones','64_elo_puro']],[231.0848148148148,231.035,204.95319444444445],atol=1e-10,rtol=0)
    for row in pd.read_csv(OUT/'diferencias_n06.csv').itertuples():
        sa,sb=row.comparacion.split(' - ')
        ci=ttest_ind(d.loc[sa,row.metrica],d.loc[sb,row.metrica],equal_var=False).confidence_interval()
        assert np.allclose([row.ic95_inf,row.ic95_sup],[ci.low,ci.high],atol=1e-12,rtol=0)
    checks=pd.read_csv(OUT/'precision_n06.csv')
    assert len(checks)==12 and checks.cumple.all()
    assert set(checks.metrica)==set(M6)

def test_effective_distribution_and_sealed_files():
    bins=pd.read_csv(AUD/'distribucion_gaps_efectivos_por_sorteo.csv')
    assert len(bins)==2700
    sums=bins.groupby(['escenario','sorteo_id']).agg(n=('n','sum'),expected=('n_partidos','first'))
    assert sums.n.equals(sums.expected) and sums.n.sum()==79200
    totals=pd.read_csv(AUD/'distribucion_gaps_efectivos_resumen.csv')
    assert np.allclose(totals.groupby('escenario').porcentaje.sum(),100)
    manifest=json.loads((OUT/'actualizacion_n06.json').read_text())
    for name,h in manifest['archivos_sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h,name
