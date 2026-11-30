"""Actualización determinista de N06 desde su auditoría; no simula torneos.

python -m scripts.update_n06_effective
"""
import csv
import io
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scripts.inputs import ROOT
from scripts.audit_n06 import OUT as AUD, SCENARIOS, TARGETS, independent_pairs
from scripts.run_validated_analysis import OUT, M6, master_key
from src.estadistica import resumir

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def figure():
    draws=json.loads((ROOT/'Datos/diseno/sorteos_60.json').read_text())
    masters={k:pd.read_csv(ROOT/'Datos/processed'/name) for k,name in [
        ('master48','equipos_master_tesis.csv'),
        ('master64_conf','equipos_master_64_confederaciones.csv'),
        ('master64_elo','equipos_master_64_elo_puro.csv')]}
    assert len(draws)==900
    rows=[]
    for d in draws:
        pairs=independent_pairs(d['groups'],masters[master_key(d['scenario'])])
        cats=pd.cut(pairs.gap_efectivo,[0,200,400,np.inf],right=False,labels=['0–199','200–399','400 o más'])
        for label in cats.cat.categories:
            rows.append(dict(escenario=d['scenario'],sorteo_id=d['draw_id'],tramo=label,n=int((cats==label).sum()),n_partidos=len(pairs)))
    bins=pd.DataFrame(rows)
    bins.to_csv(AUD/'distribucion_gaps_efectivos_por_sorteo.csv',index=False)
    totals=bins.groupby(['escenario','tramo'],sort=False)[['n','n_partidos']].sum().reset_index()
    totals['porcentaje']=100*totals.n/totals.n_partidos
    totals.to_csv(AUD/'distribucion_gaps_efectivos_resumen.csv',index=False)
    fig,ax=plt.subplots(figsize=(8,4.8));bottom=np.zeros(3)
    for label,color in zip(['0–199','200–399','400 o más'],['#4C7899','#91A9BA','#D1B07A']):
        values=totals[totals.tramo==label].set_index('escenario').loc[SCENARIOS,'porcentaje'].to_numpy()
        ax.bar(range(3),values,bottom=bottom,width=.58,label=label,color=color,edgecolor='white',linewidth=.7)
        for i,v in enumerate(values):ax.text(i,bottom[i]+v/2,f'{v:.1f}%'.replace('.',','),ha='center',va='center',fontsize=11)
        bottom+=values
    assert np.allclose(bottom,100)
    ax.set(ylim=(0,100),ylabel='Partidos de fase de grupos (%)',xticks=range(3),xticklabels=['48-redraw','64-confederaciones','64-Elo'])
    ax.spines[['top','right']].set_visible(False)
    ax.legend(title='Diferencia absoluta de Elo efectivo (puntos)',loc='upper center',bbox_to_anchor=(.5,1.19),ncol=3,frameon=False)
    fig.tight_layout()
    fig.savefig(OUT/'Distribución de diferencias absolutas de Elo.png',dpi=300,bbox_inches='tight')
    plt.close(fig)

def seal():
    from scripts.run_refined_analysis import source_hash
    provenance=OUT/'manifest.json'
    meta=json.loads(provenance.read_text())
    meta.setdefault('source_sha256_simulacion',meta['source_sha256'])
    meta['source_sha256']=source_hash()
    meta['actualizacion_n06']='Elo efectivo en ambas métricas principales; sin nuevos torneos'
    provenance.write_text(json.dumps(meta,indent=2,ensure_ascii=False))
    registry=OUT/'sha256.json';hashes=json.loads(registry.read_text())
    # Actualizar solo entradas existentes que pertenecen a N06; conservar N04/N05.
    paths=['src/metricas_paridad.py','scripts/run_validated_analysis.py',
           'scripts/audit_n06.py','scripts/document_n06_audit.py',
           'scripts/plot_current_results.py','scripts/verify_current_results.py',
           'scripts/document_refined_results.py','notebooks/06_paridad_competitiva.ipynb']
    paths += [str(p.relative_to(ROOT)) for p in OUT.glob('*n06*.csv')]
    for name in paths:
        if name in hashes:hashes[name]=sha(ROOT/name)
    registry.write_text(json.dumps(hashes,indent=2))
    files=[ROOT/name for name in paths]+[Path(__file__),ROOT/'tests/test_actualizacion_n06.py']
    files += list(AUD.glob('*.csv'))+[AUD/'manifest.json',AUD/'precision_prefijos.svg']
    files += [ROOT/'docs/resumen_N06.md',ROOT/'docs/auditoria_N06.md',OUT/'n06_diferencias.svg',OUT/'Distribución de diferencias absolutas de Elo.png',OUT/'precision_n06.csv']
    files += list((ROOT/'manuscrito').glob('*.tex'))
    files += [OUT/'verificacion_final.json',OUT/'pruebas_n06.txt']
    for path in files:
        if path.exists():hashes[str(path.relative_to(ROOT))]=sha(path)
    registry.write_text(json.dumps(hashes,indent=2))
    manifest=dict(actualizacion='Ambas métricas principales usan Elo efectivos; brecha base secundaria',
        metricas_principales=M6,metrica_secundaria='media_gap_elo_base',sorteos_por_escenario=300,
        nuevos_sorteos=0,nuevos_torneos=0,unidad_estadistica='sorteo',ic_medias='t de Student',ic_diferencias='Welch',
        source_sha256_simulacion_preservado=json.loads((OUT/'manifest.json').read_text())['source_sha256_simulacion'],
        archivos_sha256={str(p.relative_to(ROOT)):sha(p) for p in files if p.exists()})
    (OUT/'actualizacion_n06.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False))

def verify():
    manifest=json.loads((OUT/'actualizacion_n06.json').read_text())
    for name,h in manifest['archivos_sha256'].items():assert sha(ROOT/name)==h,name
    # El registro global conserva los hashes originales de los archivos ajenos a N06.
    hashes=json.loads((OUT/'sha256.json').read_text())
    for name,h in hashes.items():
        if name.startswith(('src/','Datos/')):assert sha(ROOT/name)==h,name

def main():
    detail=pd.read_csv(AUD/'diagnosticos_por_sorteo.csv')
    current=pd.read_csv(OUT/'corridas_n06.csv')
    ids=['escenario','sorteo_id']
    assert len(detail)==900 and not detail.duplicated(ids).any()
    assert detail.groupby('escenario').size().eq(300).all()
    aligned=detail.set_index(ids).loc[pd.MultiIndex.from_frame(current[ids])]
    for m in ['cba1_elo_efectivo','media_gap_elo_base']:
        assert np.allclose(current[m],aligned[m],rtol=0,atol=1e-12),m
    if 'media_gap_elo_efectivo' not in current:
        path=OUT/'corridas_n06.csv'
        reader=csv.DictReader(io.StringIO(path.read_text()))
        buf=io.StringIO();writer=csv.DictWriter(buf,fieldnames=reader.fieldnames+['media_gap_elo_efectivo'],lineterminator='\n');writer.writeheader()
        for row,value in zip(reader,aligned.media_gap_elo_efectivo):
            row['media_gap_elo_efectivo']=format(value,'.17g');writer.writerow(row)
        path.write_text(buf.getvalue())
        current=pd.read_csv(path)
    else:
        assert np.allclose(current.media_gap_elo_efectivo,aligned.media_gap_elo_efectivo,rtol=0,atol=1e-12)
    summary,diffs=resumir(current,M6+['media_gap_elo_base'])
    for name,df in [('resumen_n06',summary),('diferencias_n06',diffs)]:
        df['rol']=np.where(df.metrica.isin(M6),'principal','secundario')
        df.to_csv(OUT/f'{name}.csv',index=False)
    checks=pd.read_csv(AUD/'precision.csv')
    checks[checks.sorteos==300].to_csv(OUT/'precision_n06.csv',index=False)
    from scripts.document_n06_audit import main as document
    from scripts.plot_current_results import plot_n06
    figure();document();plot_n06();seal()

if __name__=='__main__':main()
