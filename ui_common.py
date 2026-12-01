"""Shared presentation controls. Computation lives in geonexo-engine."""
import numpy as np
import streamlit as st
from geonexo_comparison import image_figure

PLOT_CONFIG={'displayModeBar':True,'displaylogo':False,'doubleClick':'reset','scrollZoom':False,
             'modeBarButtonsToRemove':['zoomIn2d','zoomOut2d','autoScale2d','lasso2d','select2d']}
ROLES={'tatu22':'Treinamento','antilope25':'Treinamento','coala88':'Treinamento','antilope37':'Validação','botorosa47':'Teste'}
MASKS={'blocks':'Blocos','stripes':'Faixas','scattered':'Pontos dispersos'}
CATEGORIES={'missing':'Informação ausente','abstained':'Estimativa em aberto','local_deviation':'Desvio acústico local'}
LIMITATIONS=('Modelo experimental v1: campo receptivo 7 × 7, perda de textura e saída homogênea em partes de lacunas. '
    'Não há superioridade geral sobre OpenCV demonstrada. Sinal experimental de divergência não calibrado, sem capacidade útil de ordenar o erro demonstrada. '
    'Cobertura não é precisão. Regiões candidatas não são diagnóstico geológico. '
    'AMP: atenuação acústica em dB; profundidade na unidade publicada, não confirmada no CSV; azimute é índice de amostra. '
    'Relatório de inspeção assistida, sem certificação geológica.')


def theme():
    st.markdown('''<style>
.stApp{background:#F5F7F6;color:#18352E;font-family:Inter,"Segoe UI",sans-serif}
.block-container{padding:3.8rem 2rem 3rem;max-width:1600px}
h1{font-size:1.8rem!important;font-weight:650!important;letter-spacing:-.035em;margin-bottom:.1rem!important}
h2{font-size:1.3rem!important} h3{font-size:1.05rem!important}
[data-testid="stSidebar"]{background:#103B33;color:#eff7f3}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2{color:#eff7f3!important}
[data-testid="stSidebar"] [data-baseweb="radio"]{padding:5px 0}
[data-testid="stMetric"]{background:white;border:1px solid #DCE5E0;border-radius:10px;padding:12px 16px}
[data-testid="stMetricValue"]{font-size:1.6rem!important;font-weight:600}
[data-testid="stMetricLabel"]{color:#667A73;font-size:.78rem}
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button{border-radius:7px;font-size:.85rem}
[data-testid="stExpander"]{border-color:#DCE5E0;border-radius:9px}
.brand{font-size:1.65rem;letter-spacing:-.04em;font-weight:700;color:white;margin:6px 0}
.brand small{font-size:.65rem;letter-spacing:.15em;color:#b6d0c5;display:block;font-weight:400;margin-top:5px}
.kicker{font-size:.68rem;letter-spacing:.14em;text-transform:uppercase;color:#667A73;margin-top:10px}
.context{background:white;border:1px solid #DCE5E0;border-left:3px solid #176348;border-radius:8px;padding:12px 16px;margin:8px 0 16px;font-size:.88rem}
@media(max-width:800px){.block-container{padding:3.8rem 1rem 2rem}.context{font-size:.8rem}}
</style>''',unsafe_allow_html=True)


def reset_control(key,label='Restaurar visualização'):
    if st.button(label,key=f'reset-{key}'):
        st.session_state[key]=st.session_state.get(key,0)+1
    return str(st.session_state.get(key,0))


def chart(values,depth,title,limits=None,unit='AMP · dB',identity='',focus=None,abstained=None,shared_reset=None,alerts=None):
    key=f'{identity}-{title}'
    revision=reset_control(key) if shared_reset is None else shared_reset
    if int(revision): focus=None
    fig=image_figure(values,depth,title,limits,unit,revision,focus,abstained,alerts)
    st.plotly_chart(fig,use_container_width=True,key=f'{key}-{revision}',config=PLOT_CONFIG)


def quality(stats):
    cols=st.columns(4)
    for col,label,key in zip(cols,['Amostras no intervalo','Medidas na fonte','Ausentes na fonte','Mantidas em aberto'],['total','measured','missing','open']):
        col.metric(label,f"{stats[key]:,}")
    coverage=stats['coverage_gap_percent']
    st.caption(f"Medições: {stats['measured_image_percent']:.2f}% da imagem · Ausência: {stats['missing_image_percent']:.2f}% da imagem. "
        + (f"Estimativas produzidas: {stats['produced']} · Mantidas: {stats['accepted']} · Cobertura: {coverage:.2f}% da lacuna." if coverage is not None else 'Sem lacuna: cobertura de reconstrução não aplicável.'))


def contrast_controls(reference):
    a,b=st.columns(2)
    contrast=a.selectbox('Contraste',['Escala completa','P2–P98'],key='contrast')
    colors=b.selectbox('Escala de cores',['Viridis','Cividis'],key='colors')
    limits=tuple(np.nanpercentile(reference,[2,98])) if contrast=='P2–P98' else (float(np.nanmin(reference)),float(np.nanmax(reference)))
    if contrast=='P2–P98':st.caption('P2–P98 satura extremos apenas nas cores. Matrizes, métricas e previsões não mudam.')
    return limits,colors
