"""Entradas procesadas y congeladas de N01–N03."""
from pathlib import Path
import pandas as pd
from src.simulacion_torneo import construir_grupos_desde_dataframe, construir_bombos_48, construir_bloques_jornada3_desde_fixture
ROOT=Path(__file__).resolve().parents[1]
def load_inputs():
    p=ROOT/'Datos/processed'
    read=lambda name:pd.read_csv(p/name)
    m=read('equipos_master_tesis.csv')
    blocks,_=construir_bloques_jornada3_desde_fixture(read('fixture_fase_grupos_mundial_2026.csv'))
    return dict(master48=m,grupos48=construir_grupos_desde_dataframe(read('grupos_mundial_2026.csv')),bombos48=construir_bombos_48(m),bloques48=blocks,
      master64_conf=read('equipos_master_64_confederaciones.csv'),master64_elo=read('equipos_master_64_elo_puro.csv'),
      bombos64_conf=read('bombos_64_confederaciones.csv'),bombos64_elo=read('bombos_64_elo_puro.csv'),equipos_originales_48=set(m.team_name))
