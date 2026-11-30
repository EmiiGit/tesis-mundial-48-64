"""Incertidumbre Monte Carlo: t para medias y Welch para diferencias independientes."""
import numpy as np
import pandas as pd
from scipy.stats import t

def intervalo(x):
    x=np.asarray(x,dtype=float)
    if len(x)<2 or not np.isfinite(x).all():raise ValueError('Muestra insuficiente o no finita')
    se=x.std(ddof=1)/np.sqrt(len(x));h=t.ppf(.975,len(x)-1)*se
    return dict(n=len(x),estimacion=x.mean(),error_estandar=se,semiancho=h,ic95_inf=x.mean()-h,ic95_sup=x.mean()+h)

def diferencia(x,y):
    x=np.asarray(x,dtype=float);y=np.asarray(y,dtype=float)
    a=x.var(ddof=1)/len(x);b=y.var(ddof=1)/len(y);se=np.sqrt(a+b)
    df=(a+b)**2/(a*a/(len(x)-1)+b*b/(len(y)-1)) if se else np.inf
    h=t.ppf(.975,df)*se;mu=x.mean()-y.mean()
    return dict(estimacion=mu,error_estandar=se,semiancho=h,ic95_inf=mu-h,ic95_sup=mu+h,grados_libertad=df)

def unidades(df,metrics):
    if df.escenario.iloc[0]=='48_grupos_reales':return df[metrics]
    return df.groupby('sorteo_id')[metrics].mean()

def resumir(df,metrics):
    rows=[];diff=[];samples={}
    for name,g in df.groupby('escenario'):
        samples[name]=unidades(g,metrics)
        for m in metrics:rows.append(dict(escenario=name,metrica=m,**intervalo(samples[name][m])))
    for s in ['64_confederaciones','64_elo_puro']:
        for m in metrics:diff.append(dict(comparacion=s+' - 48_redraw_estructural',metrica=m,**diferencia(samples[s][m],samples['48_redraw_estructural'][m])))
    return pd.DataFrame(rows),pd.DataFrame(diff)
