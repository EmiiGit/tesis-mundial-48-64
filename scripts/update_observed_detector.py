"""Reevalúa los datos observados con ambos detectores y conserva la prueba H2H."""
import json
import pandas as pd
from scripts.inputs import ROOT,load_inputs
from src.simulacion_torneo import reconstruir_formato_48_desde_resultados_reales
from src.metricas_incentivos import analizar_torneo_incentivos_48
from src.monte_carlo_mejorado import analizar_torneo
OUT=ROOT/'Resultados/actuales'
def main():
 x=load_inputs();scores=pd.read_csv(ROOT/'Datos/processed/resultados_fase_grupos_mundial_2026.csv')
 t=reconstruir_formato_48_desde_resultados_reales(x['grupos48'],scores,x['master48'],bloques_cierre=x['bloques48'])
 old=analizar_torneo_incentivos_48(t,x['master48'])['equipos_j3'].set_index('equipo')
 new=analizar_torneo(t,x['master48']);rows=[]
 for (g,teams),flags in zip(new['groups'].items(),new['flags']):
  for i,team in enumerate(teams):
   state='clasificado' if flags['classified'][i] else 'eliminado' if flags['eliminated'][i] else 'competitivo'
   rows.append(dict(grupo=g,equipo=team,estado_anterior=old.loc[team,'estado'],estado=state,posicion_en_juego=bool(flags['position'][i])))
 pd.DataFrame(rows).to_csv(OUT/'observed_current_classifier.csv',index=False)
 (OUT/'observed_diagnosis.json').write_text(json.dumps(dict(n04=new['n04'],n05=new['n05']),indent=2))
 (OUT/'observed_cases_refined.csv').unlink(missing_ok=True)
 print(new['n04'])
if __name__=='__main__':main()
