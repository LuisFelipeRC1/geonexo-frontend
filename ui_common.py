"""Shared presentation controls. Computation lives in geonexo-engine."""
import numpy as np
import streamlit as st
from geonexo_comparison import image_figure

PLOT_CONFIG={'displayModeBar':True,'displaylogo':False,'doubleClick':'reset','scrollZoom':False,
             'modeBarButtonsToRemove':['zoomIn2d','zoomOut2d','autoScale2d','lasso2d','select2d']}
ROLES={'tatu22':'Treinamento','antilope25':'Treinamento','coala88':'Treinamento','antilope37':'Validação','botorosa47':'Teste'}
MASKS={'blocks':'Blocos','stripes':'Faixas','scattered':'Pontos dispersos'}
CATEGORIES={'missing':'Informação ausente','abstained':'Estimativa em aberto','local_deviation':'Desvio acústico local'}


def category_label(snapshot,category):
    if category=='missing' and snapshot.get('parameters',{}).get('mode')=='Lacuna simulada':
        return 'Valor ocultado no experimento'
    return CATEGORIES[category]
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
[data-testid="stSidebar"]{background:linear-gradient(165deg,#103B33 0%,#0d302b 100%);color:#eff7f3;border-right:1px solid #234f45}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2{color:#eff7f3!important}
[data-testid="stSidebarUserContent"]{padding:1.4rem 1.1rem}
[data-testid="stSidebar"] [role="radiogroup"]{counter-reset:nav;gap:5px}
[data-testid="stSidebar"] label[data-baseweb="radio"]{position:relative;width:100%;margin:0;padding:11px 12px!important;border:1px solid transparent;border-radius:9px;transition:background .15s,border-color .15s}
[data-testid="stSidebar"] label[data-baseweb="radio"]>div:first-child{display:none}
[data-testid="stSidebar"] label[data-baseweb="radio"]::before{counter-increment:nav;content:counter(nav,decimal-leading-zero);font:11px ui-monospace,monospace;letter-spacing:.02em;color:#8eafa1;min-width:23px;margin-right:8px}
[data-testid="stSidebar"] label[data-baseweb="radio"]:hover{background:#ffffff0b;border-color:#ffffff0a}
[data-testid="stSidebar"] label[data-baseweb="radio"]:has(input:checked){background:#24564a;border-color:#477d67;box-shadow:inset 3px 0 #a3d8b8}
[data-testid="stSidebar"] label[data-baseweb="radio"]:has(input:checked)::before{color:#c6efd7}
[data-testid="stSidebar"] label[data-baseweb="radio"]:focus-within{outline:2px solid #acd8c0;outline-offset:2px}
[data-testid="stSidebar"] [data-testid="stRadio"] p{font-size:.88rem!important;font-weight:450}
[data-testid="stMetric"]{background:white;border:1px solid #DCE5E0;border-radius:10px;padding:12px 16px}
[data-testid="stMetricValue"]{font-size:1.6rem!important;font-weight:600}
[data-testid="stMetricLabel"]{color:#667A73;font-size:.78rem}
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button{border-radius:7px;font-size:.85rem}
[data-testid="stExpander"]{border-color:#DCE5E0;border-radius:9px}
.brand{font-size:1.65rem;letter-spacing:-.04em;font-weight:700;color:white;margin:6px 0}
.brand small{font-size:.65rem;letter-spacing:.15em;color:#b6d0c5;display:block;font-weight:400;margin-top:5px}
.sidebar-brand{display:flex;align-items:center;gap:12px;margin:4px 0 30px}
.brand-mark{display:flex;align-items:center;justify-content:center;position:relative;width:42px;height:44px;border:1px solid #65917b;border-radius:11px;background:#ffffff08;font-size:26px;font-weight:650;color:#e2f5e9}
.brand-mark span{font-size:27px;color:#b5dba5;line-height:1}
.brand-word{font-size:1.55rem;letter-spacing:-.045em;font-weight:650;color:#f5faf7}
.brand-word small{display:block;font-size:.58rem;font-weight:500;letter-spacing:.13em;color:#a2c4b4;margin-top:3px}
.nav-section{text-transform:uppercase;font-size:.59rem;letter-spacing:.13em;color:#a2bdb1;margin:0 11px 9px}
.sidebar-status{border-top:1px solid #ffffff1c;margin:26px 9px 0;padding-top:18px;display:flex;gap:10px;align-items:flex-start;color:#c4d9cf;font-size:.77rem}
.runtime-chip{border:1px solid #537b68;border-radius:5px;padding:4px 6px;font:10px ui-monospace,monospace;letter-spacing:.04em;color:#c9dfd4}
.sidebar-status small{display:block;color:#8eafa1;font-size:.67rem;line-height:1.6;margin-top:4px}
.context.context-compact{display:flex;gap:15px;justify-content:space-between;flex-wrap:wrap;padding:8px 12px;margin:0 0 8px;font-size:.78rem}
.context-compact span{color:#667A73}
.integrity-strip{display:flex;flex-wrap:wrap;gap:8px 26px;padding:10px 12px;background:white;border:1px solid #DCE5E0;border-radius:7px;margin:6px 0}
.integrity-strip span{font-size:.72rem;color:#667A73}
.integrity-strip b{font:600 .9rem "Segoe UI",sans-serif;color:#18352E;margin-right:5px}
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


def quality(stats,compact=False):
    if compact:
        st.markdown('<div class="integrity-strip">'+''.join(f'<span><b>{stats[key]:,}</b>{label}</span>' for label,key in [('Amostras','total'),('Medidas','measured'),('Ausentes','missing'),('Em aberto','open')])+'</div>',unsafe_allow_html=True)
        return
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
