"""Adaptive presentation of existing scientific results; no inference or metrics here."""
import numpy as np
import plotly.graph_objects as go
from geonexo_comparison import image_figure,paired_figure,comparison_figure


def station_modes(has_missing,has_result):
    if not has_missing:return ['Original','Desvios acústicos']
    if not has_result:return ['Lacunas na fonte','Original','Desvios acústicos']
    return ['Comparação lado a lado','Reconstrução assistida','Previsão bruta','Original',
            'Divergência das previsões','Regiões em aberto','Desvios acústicos','Comparação detalhada · 4 painéis']


def station_figure(snapshot,mode,revision):
    original=snapshot['original'];depth=snapshot['depth'];limits=snapshot['limits'];colors=snapshot['colorscale']
    if mode=='Comparação lado a lado':
        return paired_figure(original,snapshot['reconstruction'],depth,limits,revision,snapshot['abstained_mask'],colors)
    if mode=='Comparação detalhada · 4 painéis':
        lab={'reference':original,'masked':original,'model':snapshot['raw'],'artificial_mask':~np.isfinite(original)}
        reviewed={'reconstruction':snapshot['reconstruction'],'abstained_mask':snapshot['abstained_mask']}
        return comparison_figure(lab,reviewed,depth,limits,True,revision,True,colors)
    values={'Original':original,'Lacunas na fonte':original,'Reconstrução assistida':snapshot['reconstruction'],
            'Previsão bruta':snapshot['raw'],'Desvios acústicos':snapshot['anomaly_score'],
            'Divergência das previsões':snapshot['signal'],'Regiões em aberto':np.where(snapshot['abstained_mask'],1.,np.nan)}[mode]
    acoustic=mode in ['Original','Lacunas na fonte','Reconstrução assistida','Previsão bruta']
    unit='AMP · dB' if acoustic else ('Sinal experimental' if mode=='Divergência das previsões' else 'Sinal relativo')
    fig=image_figure(values,depth,mode,limits if acoustic else None,unit,revision,
        abstained=snapshot['abstained_mask'] if mode=='Reconstrução assistida' else None)
    if acoustic:fig.data[0].colorscale=colors
    if mode=='Lacunas na fonte':
        fig.add_trace(go.Heatmap(z=np.where(~np.isfinite(original),1.,np.nan),y=depth,
            colorscale=[[0,'#8063a9'],[1,'#8063a9']],zmin=0,zmax=1,showscale=False,hoverongaps=False,
            hovertemplate='Sem medição na fonte<extra></extra>'))
    fig.update_layout(height=430,margin=dict(l=65,r=60,t=45,b=55))
    return fig
