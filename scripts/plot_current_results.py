"""Figuras reproducibles de la corrida vigente, con IC marginales del 95%."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from scripts.run_validated_analysis import OUT

def main():
    order=['48_redraw_estructural','64_confederaciones','64_elo_puro'];labels=['48-redraw','64-conf','64-Elo'];colors=['#355C7D','#C06C84','#528A75']
    s=pd.read_csv(OUT/'resumen_n04.csv');fig,axes=plt.subplots(1,2,figsize=(10,4))
    for ax,m,title,scale in zip(axes,['tasa_partidos_stakeless','weighted_stakeless_equipo'],['Partidos stakeless (%)','Índice stakeless ponderado'],[100,1]):
        d=s[s.metrica==m].set_index('escenario').loc[order]
        ax.bar(labels,d.estimacion*scale,yerr=d.semiancho*scale,color=colors,capsize=5)
        ax.set_title(title);ax.set_ylim(0,None);ax.spines[['top','right']].set_visible(False)
    fig.suptitle('300 sorteos × 60 torneos • modelo +100 para anfitrión cuando corresponde');fig.tight_layout();fig.savefig(OUT/'n04_resultados.svg');plt.close(fig)
    plot_n06()

def plot_n06():
    s=pd.read_csv(OUT/'diferencias_n06.csv');fig,axes=plt.subplots(1,2,figsize=(10,3.5))
    for ax,m,title in zip(axes,['cba1_elo_efectivo','media_gap_elo_efectivo'],['Δ CB1A efectivo','Δ brecha Elo efectiva']):
        d=s[s.metrica==m]
        ax.errorbar(d.estimacion,[1,0],xerr=d.semiancho,fmt='o',capsize=5,color='#355C7D');ax.axvline(0,color='gray',lw=1)
        ax.set_yticks([1,0],['64-conf − 48-redraw','64-Elo − 48-redraw']);ax.set_title(title);ax.set_ylim(-.6,1.6);ax.spines[['top','right']].set_visible(False)
    fig.suptitle('Diferencias e IC95% • valores negativos indican mayor paridad');fig.tight_layout();fig.savefig(OUT/'n06_diferencias.svg',metadata={'Date':None});plt.close(fig)
if __name__=='__main__':main()
