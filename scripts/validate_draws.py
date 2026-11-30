"""Reproduce los 900 sorteos publicados y valida sus restricciones con N03."""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np,pandas as pd
from scripts.inputs import ROOT,load_inputs
from src.simulacion_torneo import sortear_grupos_48,sortear_grupos_64,validar_sorteo_48,validar_sorteo_64

def one(d):
    x=load_inputs();s=d['scenario'];key='bombos48' if s.startswith('48') else 'bombos64_conf' if s=='64_confederaciones' else 'bombos64_elo'
    fn=sortear_grupos_48 if s.startswith('48') else sortear_grupos_64
    groups,detail=fn(x[key],np.random.default_rng(d['seed']))
    (validar_sorteo_48 if s.startswith('48') else validar_sorteo_64)(detail)
    assert groups==d['groups'],(s,d['draw_id'])
    return dict(escenario=s,sorteo_id=d['draw_id'],reproducido=True,valido=True)
if __name__=='__main__':
    ds=json.loads((ROOT/'Datos/diseno/sorteos.json').read_text())
    with ProcessPoolExecutor(max_workers=6) as pool:rows=list(pool.map(one,ds,chunksize=5))
    pd.DataFrame(rows).to_csv(ROOT/'Resultados/actuales/validacion_900_sorteos.csv',index=False)
    print('900 sorteos reproducidos y válidos')
