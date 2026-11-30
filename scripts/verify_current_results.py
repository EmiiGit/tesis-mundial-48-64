"""Verifica la corrida informativa 300×60 y la comparación emparejada con v1."""
import hashlib,json,platform
import numpy as np,pandas as pd
from scripts.inputs import ROOT
from scripts.run_validated_analysis import M4,M5
from scripts.run_refined_analysis import OUT,BASE,source_hash,validate_calendar

def main():
    frames={name:pd.read_csv(OUT/f'corridas_{name}.csv.gz') for name in ['n04','n05']}
    ids=['escenario','sorteo_id','rep','seed_torneo'];a=frames['n04'];b=frames['n05']
    for name,df in frames.items():
        assert len(df)==56000 and not df.duplicated(ids[:3]).any()
        assert df.seed_torneo.nunique()==56000
        assert df.host_advantage_elo.eq(100).all() and df.detector.eq('informativo_v2').all()
        assert len(df[df.escenario=='48_grupos_reales'])==2000
        for s,g in df[df.sorteo_id>0].groupby('escenario'):
            assert g.sorteo_id.nunique()==300 and g.groupby('sorteo_id').size().eq(60).all()
    assert a[ids].equals(b[ids])
    assert np.allclose(a.tasa_equipos_stakeless,a.tasa_equipos_ya_clasificados+a.tasa_equipos_ya_eliminados)
    assert np.allclose(a.tasa_partidos_stakeless,a.tasa_partidos_debilmente_stakeless+a.tasa_partidos_fuertemente_stakeless)
    assert b.loc[b.escenario.str.startswith('64'),M5[:2]].eq(0).all().all()
    assert (b[M5[3]]<=b[M5[2]]).all()
    seeds=json.loads((ROOT/'Datos/diseno/sorteos_60.json').read_text());old=json.loads((ROOT/'Datos/diseno/sorteos.json').read_text())
    for before,after in zip(old,seeds):
        assert before['groups']==after['groups'] and before['seed']==after['seed']
        assert before['tournament_seeds']==after['tournament_seeds'][:15]
    for s in {d['scenario'] for d in seeds}:
        signatures={tuple(sorted(tuple(sorted(g)) for g in d['groups'].values())) for d in seeds if d['scenario']==s}
        assert len(signatures)==300
    updated=(OUT/'actualizacion_n06.json').exists()
    if updated:
        from scripts.update_n06_effective import verify
        verify()
    else:
        for name,sha in json.loads((BASE/'sha_n06.json').read_text()).items():assert hashlib.sha256((OUT/name).read_bytes()).hexdigest()==sha
    execution=json.loads((OUT/'ejecucion_notebooks.json').read_text());assert len(execution)==6 and all(x['estado']=='ok' for x in execution)
    assert source_hash()==json.loads((OUT/'manifest.json').read_text())['source_sha256']
    checks=pd.read_csv(OUT/'precision.csv');assert len(checks)==6
    # Una meta incumplida debe informarse; no cambiar automáticamente el diseño.
    statuses=checks.cumple.astype(bool);n_pass=int(statuses.sum())
    proof=dict(torneos=56000,semillas_torneo_unicas=56000,sorteos=900,replicas_por_sorteo=60,modelo=100,detector='informativo_v2',
        objetivos_precision_cumplidos=n_pass,objetivos_precision_evaluados=6,notebooks_ejecutados=6,metodo_ejecucion=execution[0]['metodo'],
        calendario=validate_calendar(),primeros_15_preservados=True,n06_sin_cambios=not updated,n06_actualizado_elo_efectivo=updated,python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,source_sha256=json.loads((OUT/'manifest.json').read_text())['source_sha256'])
    (OUT/'verificacion_final.json').write_text(json.dumps(proof,indent=2))
    paths=list((ROOT/'src').glob('*.py'))+list((ROOT/'scripts').glob('*.py'))+list((ROOT/'Datos/diseno').glob('*.json'))+list((ROOT/'notebooks').glob('*.ipynb'))+list(OUT.glob('*.csv'))+list(OUT.glob('*.csv.gz'))
    (OUT/'sha256.json').write_text(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)},indent=2))
    print(proof)
if __name__=='__main__':main()
