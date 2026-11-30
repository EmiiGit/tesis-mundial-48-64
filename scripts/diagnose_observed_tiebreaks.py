"""Exact W/D/L proof for observed Jordan/Panama cases using H2H points.
The old detector is retained only for comparison; the final outputs use v2.
"""
from pathlib import Path
import sys,itertools,json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.inputs import load_inputs
from src.simulacion_torneo import reconstruir_formato_48_desde_resultados_reales
from src.metricas_incentivos import analizar_torneo_incentivos_48
from src.simulacion_grupos import simular_grupo
OUT=ROOT/'Resultados/actuales';OUT.mkdir(exist_ok=True)
def main():
 x=load_inputs();scores=pd.read_csv(ROOT/'Datos/processed/resultados_fase_grupos_mundial_2026.csv')
 tournament=reconstruir_formato_48_desde_resultados_reales(x['grupos48'],scores,x['master48'],bloques_cierre=x['bloques48'])
 analysis=analizar_torneo_incentivos_48(tournament,x['master48'])
 rows=[];checks=[]
 for group,target in [('J','Jordan'),('L','Panama')]:
  observed=scores[scores.group==group];prior=observed[observed.matchday<3];last=observed[observed.matchday==3]
  teams=x['grupos48'][group];points={name:0 for name in teams};played=[]
  for g in prior.itertuples():
   pa,pb=(3,0) if g.goals_a>g.goals_b else ((0,3) if g.goals_a<g.goals_b else (1,1))
   points[g.team_a]+=pa;points[g.team_b]+=pb;played.append((g.team_a,g.team_b,pa,pb))
  generated=tournament['resultados_grupos'][group]['snapshots']['tabla_pre_jornada_3'].set_index('equipo').PTS.to_dict()
  assert points==generated
  for k,outcomes in enumerate(itertools.product([(3,0),(1,1),(0,3)],repeat=2)):
   final=points.copy();fixtures=played.copy()
   for game,(pa,pb) in zip(last.itertuples(),outcomes):
    final[game.team_a]+=pa;final[game.team_b]+=pb;fixtures.append((game.team_a,game.team_b,pa,pb))
   # Independent check of the actual table builder on a representative score
   # for each W/D/L pattern. The H2H-points proof below covers all score sizes.
   fixed=[dict(jornada=int(g.matchday),equipo_a=g.team_a,equipo_b=g.team_b,goles_a=int(g.goals_a),goles_b=int(g.goals_b)) for g in prior.itertuples()]
   for game,(pa,pb) in zip(last.itertuples(),outcomes):
    ga,gb=(1,0) if pa>pb else ((0,1) if pa<pb else (0,0))
    fixed.append(dict(jornada=3,equipo_a=game.team_a,equipo_b=game.team_b,goles_a=ga,goles_b=gb))
   built=simular_grupo(teams,df_master_teams=x['master48'],resultados_fijos=fixed)
   final_table=built['tabla_final'].set_index('equipo')
   assert int(final_table.loc[target,'posicion'])==4
   if group=='J':assert int(final_table.loc['Argentina','posicion'])==1
   for name in [target]+(['Argentina'] if group=='J' else []):
    tied=[e for e in teams if final[e]==final[name]];h2h={e:0 for e in tied}
    for a,b,pa,pb in fixtures:
     if a in h2h and b in h2h:h2h[a]+=pa;h2h[b]+=pb
    above=sum(v>final[name] for v in final.values())
    lo=1+above+sum(h2h[e]>h2h[name] for e in tied if e!=name)
    hi=1+above+sum(h2h[e]>=h2h[name] for e in tied if e!=name)
    rows.append(dict(group=group,team=name,outcome_id=k,final_points=final[name],best_rank_h2h_points=lo,worst_rank_h2h_points=hi))
 result=pd.DataFrame(rows)
 for team,rank in [('Jordan',4),('Panama',4),('Argentina',1)]:
  sub=result[result.team==team];assert len(sub)==9
  assert (sub.best_rank_h2h_points==rank).all() and (sub.worst_rank_h2h_points==rank).all()
  checks.append(dict(team=team,all_nine_outcomes_rank=rank,current_status=analysis['equipos_j3'].set_index('equipo').loc[team,'estado']))
 result.to_csv(OUT/'observed_h2h_proof.csv',index=False)
 analysis['equipos_j3'].to_csv(OUT/'observed_current_classifier.csv',index=False)
 (OUT/'observed_diagnosis.json').write_text(json.dumps(checks,indent=2))
 teams=analysis['equipos_j3'].set_index('equipo');cases=[]
 for first,second in [('Argentina','Jordan'),('England','Panama'),('France','Norway'),('Mexico','Czechia')]:
  left,right=teams.loc[first],teams.loc[second]
  corrected_right='eliminado' if second in ['Jordan','Panama'] else right.estado
  cases.append(dict(team_a=first,team_b=second,weight_a=left.W_vs_rival,
   current_state_a=left.estado,current_state_b=right.estado,
   refined_state_a=left.estado,refined_state_b=corrected_right,
   n_stakeless_refined=int(left.estado!='competitivo')+int(corrected_right!='competitivo'),
   note='Observed classification, not simulated frequency; H2H refinement proved for Jordan/Panama.'))
 pd.DataFrame(cases).to_csv(OUT/'observed_cases_refined.csv',index=False)
 from scripts.update_observed_detector import main as update
 update()
 print(json.dumps(checks,indent=2))
if __name__=='__main__':main()

