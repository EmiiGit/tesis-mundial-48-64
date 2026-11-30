"""Enumera las 81 historias W/D/L de J1–J2, sin depender de Elo o Poisson."""
from itertools import product
import numpy as np,pandas as pd,pytest
from src.monte_carlo import grupo_metricas,FIXTURE,REPARTO
from src.metricas_incentivos import clasificar_equipo_pre_j3_48,clasificar_equipo_pre_j3_64
from src.metricas_intergrupal_colusion import evaluar_colusion_partido
NAMES=list('ABCD');MATCHES=[dict(equipo_a='A',equipo_b='D'),dict(equipo_a='B',equipo_b='C')]
@pytest.mark.parametrize('fmt,previous',[(64,()),(48,()),(48,(0,1,2,3)),(48,(3,)*8),(48,(0,1,2,3,4,5,6,7,3,4,5))])
def test_all_wdl_histories(fmt,previous):
    for history in product(REPARTO,repeat=4):
        pts=np.zeros(4,dtype=int)
        for (a,b),(pa,pb) in zip(FIXTURE[:4],history):pts[a]+=pa;pts[b]+=pb
        tab=pd.DataFrame(dict(equipo=NAMES,PJ=[2]*4,PTS=pts))
        context=dict(cantidad_grupos_finalizados_antes=len(previous),terceros_conocidos_antes=pd.DataFrame({'PTS':previous}))
        fast=grupo_metricas(tuple(map(int,pts)),fmt,previous)
        for i,name in enumerate(NAMES):
            ref=clasificar_equipo_pre_j3_64(tab,name,MATCHES) if fmt==64 else clasificar_equipo_pre_j3_48(tab,name,MATCHES,context)
            assert fast['classified'][i]==(ref['estado']=='clasificado')
            assert fast['eliminated'][i]==(ref['estado']=='eliminado')
            assert fast['position'][i]==ref['posicion_en_juego']
        for i in range(2):
            ref=evaluar_colusion_partido(tab,MATCHES,i,fmt,context if fmt==48 else None)
            assert fast['strict'][i]==ref['colusion_condicional_estricta']
            assert fast['robust'][i]==ref['colusion_robusta_ex_ante']
