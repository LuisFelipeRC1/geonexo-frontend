from __future__ import annotations

import os
import threading
from pathlib import Path

APP_CACHE = Path(__file__).resolve().parent / '.cache'
os.environ.setdefault('HF_HOME', str(APP_CACHE / 'huggingface'))

import numpy as np
import plotly.graph_objects as go
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError
from geonexo.data import WELLS
from geonexo_frontend import load_demo_catalog, resolve_model_config
from geonexo_comparison import comparison_figure, image_figure

st.set_page_config(page_title='GeoNexo · Da imagem à revisão', page_icon='◈', layout='wide')
st.markdown('''<style>
.stApp {background:#f4f7f5;color:#183b35}
.block-container {padding-top:2rem;max-width:1480px}
h1,h2,h3 {color:#143e36;letter-spacing:-.025em}
[data-testid="stSidebar"] {background:#e7efea;border-right:1px solid #cdded5}
[data-testid="stMetric"] {background:#fff;border:1px solid #d6e2dc;border-radius:14px;padding:14px 18px}
[data-testid="stMetricLabel"] {color:#526e64}
.hero {background:#123e35;border-radius:22px;padding:26px 32px;margin:0 0 20px;color:#f5faf7}
.hero h1 {color:#fff;font-size:2.5rem;margin:4px 0 10px}
.hero p {color:#c4d9cf;max-width:850px;font-size:1.05rem;margin:0}
.eyebrow {text-transform:uppercase;letter-spacing:.15em;font-size:.75rem;color:#b8dbb5}
.legend {display:flex;gap:12px;flex-wrap:wrap;padding:8px 0 16px;font-size:.86rem}
.legend span {background:white;border:1px solid #d6e2dc;border-radius:20px;padding:6px 13px}
@media(max-width:700px) {.hero {padding:20px} .hero h1 {font-size:1.8rem}}
</style>''', unsafe_allow_html=True)

PLOT_CONFIG = {'displayModeBar': True, 'displaylogo': False, 'doubleClick': 'reset', 'scrollZoom': False, 'modeBarButtonsToRemove': ['zoomIn2d','zoomOut2d','autoScale2d','lasso2d','select2d']}
ROLES = {'tatu22': 'Treinamento', 'antilope25': 'Treinamento', 'coala88': 'Treinamento',
         'antilope37': 'Validação', 'botorosa47': 'Teste'}
MASKS = {'blocks': 'Blocos', 'stripes': 'Faixas', 'scattered': 'Pontos dispersos'}


@st.cache_resource(show_spinner=False)
def cached_well(well_id):
    return load_demo_catalog(os.getenv('GEONEXO_DATA_CACHE', str(APP_CACHE / 'waid')), well_id)[well_id]


@st.cache_resource(show_spinner=False)
def cached_natural_well():
    from geonexo.data import load_natural_gap_example
    return load_natural_gap_example(os.getenv('GEONEXO_DATA_CACHE', str(APP_CACHE / 'waid')))


@st.cache_resource(ttl=1800, show_spinner=False)
def cached_model(repo_id, revision, token):
    import torch
    from geonexo.model import load_model
    from geonexo.model_hub import download_model_bundle
    torch.set_num_threads(1)
    bundle = download_model_bundle(repo_id, revision=revision, token=token, cache_dir=os.getenv('HF_HOME'))
    return (load_model(bundle.weights_path, architecture=bundle.metadata.get('architecture', 'unknown')),
            bundle.metadata, bundle.commit_sha, threading.Lock())


@st.cache_data(ttl=1800, max_entries=8, show_spinner=False)
def cached_lab(sha, well_id, start, count, kind, fraction, seed, _well, _model, _lock):
    from geonexo.service import evaluate_interval
    with _lock:
        return evaluate_interval(_well, _model, _well.depth[start:start+count],
                                 _well.values[start:start+count], start, kind, fraction, seed)


@st.cache_data(ttl=1800, max_entries=8, show_spinner=False)
def cached_analysis(sha, well_id, start, count, _well, _model, _lock):
    from geonexo.service import analyze_interval
    with _lock:
        return analyze_interval(_well, _model, _well.depth[start:start+count],
                                _well.values[start:start+count], start, 1e9)


def reset_control(key, label='Restaurar imagem completa'):
    if st.button(label, key=f'reset-{key}', use_container_width=True):
        st.session_state[key] = st.session_state.get(key, 0) + 1
    return str(st.session_state.get(key, 0))


def chart(values, depth, title, limits=None, unit='AMP · dB', identity='', focus=None, abstained=None, shared_reset=None, alerts=None):
    key = f'{identity}-{title}'
    revision = reset_control(key) if shared_reset is None else shared_reset
    if (st.session_state.get(key, 0) if shared_reset is None else int(shared_reset)):
        focus = None
    fig = image_figure(values, depth, title, limits, unit, revision, focus, abstained, alerts)
    st.plotly_chart(fig, use_container_width=True, key=f'{key}-{revision}', config=PLOT_CONFIG)


def open_lab():
    st.session_state['workspace'] = 'GeoNexo Lab'


def display_alerts(reference, depth, limits, identity):
    from geonexo.anomalies import local_anomaly_scores, rank_alerts
    scores = local_anomaly_scores(reference)
    scores[~np.isfinite(reference)] = 0
    alerts = rank_alerts(scores, depth)
    st.subheader('Regiões atípicas · fila de revisão')
    st.write('O detector procura valores que destoam da vizinhança acústica. Selecione uma região para encontrá-la na imagem medida.')
    selection = st.selectbox('Localizar alerta', range(len(alerts)+1),
        format_func=lambda i: 'Imagem completa' if i == 0 else f"A{i:02d} · profundidade {alerts[i-1]['depth_from']:.3f}–{alerts[i-1]['depth_to']:.3f}",
        key=f'alert-{identity}')
    focus = alerts[selection-1] if selection else None
    if selection and st.button('Localizar na imagem', key=f'locate-{identity}'):
        st.session_state[f'alerts-reset-{identity}-{selection}'] = 0
    shared = reset_control(f'alerts-reset-{identity}-{selection}', 'Restaurar imagens relacionadas')
    a,b = st.columns(2)
    with a:
        chart(reference, depth, 'Imagem original · contorno do alerta', limits, identity=f'{identity}-{selection}', focus=focus, shared_reset=shared, alerts=alerts)
    with b:
        chart(scores, depth, 'Desvio local · intensidade relativa', unit='Desvio / σ local', identity=f'{identity}-{selection}', focus=focus, shared_reset=shared, alerts=alerts)
    if alerts:
        st.dataframe([{'Alerta': f'A{i:02d}', 'Profundidade inicial': a['depth_from'], 'Profundidade final': a['depth_to'],
            'Amostra inicial': a['azimuth_from'], 'Amostra final': a['azimuth_to'], 'Sinal local': round(a['score'],3),
            'Motivo': 'Desvio da vizinhança acústica'} for i,a in enumerate(alerts,1)], use_container_width=True, hide_index=True)
    else:
        st.info('Nenhum candidato ultrapassou o critério de desvio local neste recorte.')
    st.caption('Método: diferença absoluta em relação à média de uma janela 11 × 11, dividida pelo desvio padrão local. '
               'A vizinhança é circular no azimute; na profundidade, os valores de borda são replicados sem ligar o início ao final. '
               'Agrupa linhas contíguas e indica o pico azimutal, não a extensão de uma estrutura geológica. '
               'Limiar de seleção: maior entre 2 e média + 1,5 desvios dos máximos por linha. Não é diagnóstico.')


def display_metrics(lab, report, threshold):
    from geonexo.lab_metrics import error_maps, risk_coverage, signal_distribution
    st.subheader('03 · Compare o erro, junto com a cobertura')
    st.write('O original guardado permite medir o erro onde ocultamos dados. MAE é o erro absoluto médio; RMSE dá mais peso aos erros grandes. Menores são melhores.')
    rows = []
    for stage, label, n in [('before','Toda a lacuna',report['before_count']), ('after','Apenas pixels mantidos',report['after_count'])]:
        for method, name in [('baseline','OpenCV'), ('model','CNN')]:
            scores = report[stage][method]
            rows.append({'Avaliação': label, 'Método': name, 'Pixels comparados': n,
                         'MAE (dB)': f"{scores['mae']:.4f}" if scores else 'Não aplicável',
                         'RMSE (dB)': f"{scores['rmse']:.4f}" if scores else 'Não aplicável'})
    st.table(rows)
    if not report['after_count']:
        st.info('Não aplicável — nenhuma estimativa mantida para comparação. Ausência de erro calculável não significa erro zero.')
    st.caption('OpenCV e CNN usam exatamente os mesmos pixels em cada etapa. A política é aplicada à CNN; o OpenCV é avaliado nesse mesmo subconjunto para comparação justa. Menor cobertura não garante menor erro.')
    with st.expander('Análise técnica · percentis, histograma e erro versus cobertura', expanded=False):
        show_technical = st.checkbox('Carregar gráficos técnicos')
        if show_technical:
            distribution = signal_distribution(lab)
            st.dataframe([{'Percentil':k, 'Sinal':v} for k,v in distribution['quantiles'].items()], hide_index=True, use_container_width=True)
            edges = np.asarray(distribution['edges'])
            if edges.size:
                fig = go.Figure(go.Bar(x=(edges[:-1]+edges[1:])/2, y=distribution['histogram'], marker_color='#26765d'))
                fig.add_vline(x=threshold, line_color='#b44823', annotation_text='Limiar atual')
                fig.update_layout(height=270, xaxis_title='Sinal para revisão', yaxis_title='Pixels ocultados', margin=dict(t=30,b=40))
                st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG)
            st.caption(f"{report['rejected']} pixels retirados no limiar {threshold:.3f}; {distribution['invalid']} sinais não finitos. Sinal = divergência entre oito previsões, normalizada pelo intervalo P99–P1 da entrada medida. Não é probabilidade de erro.")
            curve = risk_coverage(lab, threshold)
            fig = go.Figure()
            for metric in ['mae','rmse']:
                fig.add_trace(go.Scatter(x=[p['coverage'] for p in curve],
                    y=[p['after']['model'][metric] if p['after']['model'] else None for p in curve],
                    customdata=[[p['threshold'],p['abstention']] for p in curve], mode='lines+markers', name=metric.upper(),
                    hovertemplate='Mantido %{x:.1f}%<br>Erro %{y:.4f} dB<br>Limiar %{customdata[0]:.4f}<br>Retirado %{customdata[1]:.1f}%<extra>%{fullData.name}</extra>'))
            fig.add_vline(x=report['coverage'], line_dash='dot', annotation_text='Política atual')
            fig.update_layout(height=330, xaxis_title='Cobertura da lacuna (%)', yaxis_title='Erro nos pixels mantidos (dB)', margin=dict(t=30,b=40))
            st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG)
            st.caption('Cada ponto reaplica um limiar às mesmas previsões em cache. Não há nova inferência. A curva descreve este experimento; não escolhe uma política ótima nem demonstra calibração.')
    if st.checkbox('Abrir mapas de erro e divergência'):
        errors = error_maps(lab)
        maximum = max(float(np.nanmax(values)) for values in errors.values())
        shared = reset_control(f'errors-reset-{identity}', 'Restaurar mapas de erro')
        a,b = st.columns(2)
        with a:
            chart(errors['baseline'], depth, 'Erro absoluto · OpenCV', (0,maximum), 'Erro · dB', identity, shared_reset=shared)
        with b:
            chart(errors['model'], depth, 'Erro absoluto · CNN', (0,maximum), 'Erro · dB', identity, shared_reset=shared)
        signal = np.where(np.asarray(lab['artificial_mask'],bool), np.asarray(lab['uncertainty_score'],float), np.nan)
        chart(signal, depth, 'Divergência entre previsões', unit='Sinal relativo', identity=identity)
        st.caption('Os dois mapas de erro compartilham sua escala, separada da escala acústica. A divergência tem escala própria e não mede erro observado.')


with st.sidebar:
    st.markdown('## ◈ GeoNexo')
    st.caption('Leitura assistida de imagens acústicas')
    mode = st.radio('Espaço de trabalho', ['Demonstração guiada','Explorar imagem','IA e incerteza','Alertas','GeoNexo Lab'], key='workspace')
    st.divider()
    st.markdown('**Medido → estimado → revisado**')
    st.caption('Uma cor é um valor acústico. Uma estimativa é uma proposta. Uma região em aberto pede revisão do especialista.')

st.markdown('''<div class="hero"><div class="eyebrow">GeoNexo / visualizador inteligente</div>
<h1>Da informação ausente à decisão assistida.</h1><p>Compare a medição, a reconstrução e a decisão de manter um trecho em aberto. O especialista continua no controle.</p></div>''', unsafe_allow_html=True)
with st.expander('Primeira visita? Entenda a imagem em 30 segundos', expanded=True):
    st.write('Esta é uma imagem acústica real da parede de um poço, como um cilindro aberto e estendido sobre uma mesa. '
             'Cada linha acompanha a profundidade e cada coluna é uma posição amostrada ao redor da parede. As cores representam atenuação acústica em dB; não são fotografias nem tipos de rocha.')
    st.caption('Profundidade: valores publicados, sem unidade confirmada no CSV AMP. Horizontal: 180 índices de amostra, não graus. Dados Petrobras WAID · CC BY 4.0.')

demo = mode == 'Demonstração guiada'
lab_mode = demo or mode == 'GeoNexo Lab'
natural_example = mode == 'IA e incerteza' and st.sidebar.toggle('Ver lacuna natural · ANTILOPE-37', value=False)
if demo:
    well_id, start, count, kind, fraction, seed = 'tatu22',0,64,'blocks',.18,7
elif natural_example:
    well_id, start, count, kind, fraction, seed = 'antilope37',0,64,'natural',0.,7
    st.sidebar.caption('AMP09 · últimas 64 linhas. Duas linhas ausentes no final do perfil; sem contexto abaixo e sem referência verdadeira na lacuna.')
else:
    with st.sidebar.form('intervalo'):
        well_id = st.selectbox('Poço', list(WELLS), format_func=lambda k: f'{WELLS[k][0]} · {ROLES[k]}')
        region = st.selectbox('Região da amostra', ['Início','Centro','Final','Personalizada'])
        kind = st.selectbox('Formato da lacuna', list(MASKS), format_func=MASKS.get) if lab_mode else 'blocks'
        fraction = st.slider('Fração solicitada (%)',5,40,18)/100 if lab_mode else .18
        with st.expander('Configurações avançadas'):
            custom_start = st.slider('Primeira linha',0,176,0,8)
            count = st.select_slider('Quantidade de linhas', [32,64], value=64)
            seed = st.number_input('Semente da máscara',0,10000,7) if lab_mode else 7
        st.form_submit_button('Executar experimento' if lab_mode else 'Abrir recorte', use_container_width=True)
    start = {'Início':0, 'Centro':88, 'Final':240-count, 'Personalizada':custom_start}[region]
try:
    with st.spinner('Abrindo a amostra WAID selecionada…'):
        well = cached_natural_well() if natural_example else cached_well(well_id)
except Exception as exc:
    st.error(f'Não foi possível abrir os dados WAID: {exc}')
    st.stop()
reference, depth = well.values[start:start+count], well.depth[start:start+count]
identity = f'{mode}-{well_id}-{start}-{count}-{kind}-{fraction}-{seed}'
limits = (float(np.nanmin(reference)),float(np.nanmax(reference)))
st.caption(f'{well.well_name} · {ROLES[well_id]} do modelo v1 · {len(depth)} × {reference.shape[1]} amostras · DEPTH {depth[0]:.3f}–{depth[-1]:.3f}')
if lab_mode:
    st.caption('Este poço participou do treinamento: demonstração, não avaliação independente.' if ROLES[well_id] == 'Treinamento'
               else f'Poço reservado para {ROLES[well_id].lower()} no treino v1. Um único recorte não resume a generalização do modelo.')
contrast = st.radio('Contraste da imagem', ['Escala completa','Realçar detalhes (P2–P98)'], horizontal=True)
if contrast != 'Escala completa':
    limits = tuple(np.nanpercentile(reference,[2,98]))
    st.caption('Contraste visual: extremos abaixo de P2 e acima de P98 saturam as cores. Os valores, as métricas e as previsões permanecem intactos. Todos os painéis acústicos usam os mesmos limites.')

if mode == 'Explorar imagem':
    chart(reference,depth,'Imagem original · amostras medidas',limits,identity=identity)
    st.info('As cinco amostras padrão não têm lacunas naturais. No Lab você pode ocultar dados de propósito e comparar a estimativa com o original.')
    st.button('Experimentar uma lacuna no Lab', on_click=open_lab)
elif mode == 'Alertas':
    display_alerts(reference,depth,limits,identity)
elif mode == 'IA e incerteza' and np.isfinite(reference).all():
    st.info('Este recorte está completo. Mover um limiar não mudaria a imagem: todos os valores medidos são preservados. O modelo nem precisa ser carregado.')
    chart(reference,depth,'Imagem completa · nenhuma inferência necessária',limits,identity=identity)
    st.button('Criar uma lacuna simulada no Lab', on_click=open_lab)
else:
    try:
        try:
            secrets = dict(st.secrets)
        except StreamlitSecretNotFoundError:
            secrets = {}
        repo, rev, token = resolve_model_config(secrets)
        with st.sidebar.expander('Modelo e atualização'):
            revision_input = st.text_input('Revisão do modelo (branch, tag ou commit)', rev)
            if st.button('Aplicar revisão / buscar atualização'):
                st.session_state['model_revision'] = revision_input
                cached_model.clear()
                cached_lab.clear()
                cached_analysis.clear()
            revision = st.session_state.get('model_revision', rev)
        with st.spinner('Carregando o modelo público para CPU…'):
            model,metadata,sha,model_lock = cached_model(repo,revision,token)
        st.sidebar.caption(f"{metadata.get('artifact_version','CNN')} · CPU · {sha[:12]}")
    except Exception as exc:
        st.error('Não foi possível carregar este modelo. Explore a imagem original ou verifique a revisão e a arquitetura do bundle.')
        with st.expander('Detalhes para suporte'):
            st.code(str(exc))
        st.stop()
    if lab_mode:
        from geonexo.service import review_lab_result
        from geonexo.lab_metrics import policy_metrics
        st.subheader('01 · Oculte um trecho e observe a reconstrução')
        st.write('O original fica guardado para conferir o resultado. A CNN recebe a imagem incompleta e a máscara, sem acesso aos valores escondidos.')
        with st.spinner('Reconstruindo o recorte uma vez…'):
            lab = cached_lab(sha,well_id,start,count,kind,fraction,int(seed),well,model,model_lock)
        st.subheader('02 · Decida quanto manter e quanto revisar')
        policy = st.radio('Política de revisão', ['Maior cobertura','Mais revisão','Ajustar manualmente'], horizontal=True, index=0)
        threshold = {'Maior cobertura':.20,'Mais revisão':.08}.get(policy,.08)
        if policy == 'Ajustar manualmente':
            threshold = st.slider('Limiar do sinal para revisão',0.,.30,.08,.005)
        result, report = review_lab_result(lab,threshold), policy_metrics(lab,threshold)
        cols = st.columns(3)
        cols[0].metric('Ocultados na imagem',f"{report['total']:,}",f"{report['hidden_percent']:.2f}% do recorte",delta_color='off')
        cols[1].metric('Estimativas mantidas',f"{report['accepted']:,}",f"{report['coverage']:.2f}% da lacuna",delta_color='off')
        cols[2].metric('Em aberto para revisão',f"{report['rejected']:,}",f"{report['abstention']:.2f}% da lacuna",delta_color='off')
        st.caption(f"Previsões brutas válidas: {report['valid']} / {report['total']}. Fração solicitada: {fraction:.0%}; a máscara em blocos pode ultrapassar essa fração. Limiar atual: {threshold:.3f}. Trocar a política reutiliza a mesma inferência.")
        if report['coverage'] <= 10:
            st.warning('Quase toda a lacuna ficou em aberto.' if report['accepted'] else 'Nenhuma estimativa foi mantida. A previsão bruta continua no painel 03.')
        elif report['accepted'] == report['total']:
            st.info('Toda a lacuna foi preenchida pelo critério atual. Isso não comprova que as estimativas estejam corretas.')
        st.markdown('<div class="legend"><span>Cores · valor acústico</span><span>Contorno pontilhado · trecho ocultado</span><span>🟨 Amarelo · retirado para revisão</span><span>Escuro · sem valor</span></div>',unsafe_allow_html=True)
        a,b,c = st.columns([1,1,1])
        with a:
            reveal = st.toggle('Revelar o original guardado',value=not demo)
        with b:
            overlay = st.toggle('Destacar regiões em aberto',value=True)
        with c:
            reset = reset_control('comparison_reset','Restaurar zoom dos quatro gráficos')
        revision = f'{identity}-{sha}-{reset}'
        fig = comparison_figure(lab,result,depth,limits,overlay,revision,reveal)
        st.plotly_chart(fig,use_container_width=True,key=f'comparison-{revision}',config=PLOT_CONFIG)
        st.caption('Arraste em qualquer painel para ampliar: os quatro acompanham o mesmo recorte. Para voltar, use Restaurar zoom dos quatro gráficos ou duplo clique. Ocultar o amarelo não devolve as estimativas retiradas; elas continuam ausentes no painel 04.')
        st.info('O sinal para revisão mede divergência entre oito previsões. Não é probabilidade de erro nem confiança calibrada. Um limiar menor retira mais estimativas, sem garantir maior precisão.')
        display_metrics(lab,report,threshold)
        if st.checkbox('04 · Investigar regiões atípicas na imagem original'):
            display_alerts(reference,depth,limits,identity)
        with st.expander('Roteiro para a banca · 45 segundos'):
            st.write('1. Comece em Maior cobertura: toda a lacuna é preenchida. 2. Troque para Mais revisão: parte fica em aberto. 3. Revele o original guardado. 4. Compare os erros e a cobertura. Explique: o valor está em separar medição, estimativa e revisão; não em prometer superioridade da IA.')
            st.caption(f'Caso: {well_id}, linha {start}, {count} linhas, {kind}, fração {fraction}, semente {seed}. Modelo {sha}.')
    else:
        from geonexo.service import review_lab_result
        st.subheader('Lacuna natural · final do perfil de ANTILOPE-37')
        st.write('O WAID publica 360 amostras ausentes nas duas últimas linhas de AMP09 (sentinela −9999). Não foram escondidas pelo GeoNexo. A falta de contexto abaixo do intervalo limita a reconstrução.')
        threshold = st.slider('Limiar do sinal para revisão',0.,.30,.08,.005)
        raw = cached_analysis(sha,f'{well_id}-{kind}',start,count,well,model,model_lock)
        reviewed = review_lab_result({'masked':raw['original'],'model':raw['reconstruction'],
                                      'uncertainty_score':raw['uncertainty_score']},threshold)
        cols=st.columns(2)
        cols[0].metric('Estimativas mantidas',int(np.sum(reviewed['estimated_mask'])))
        cols[1].metric('Em aberto para revisão',int(np.sum(reviewed['abstained_mask'])))
        shared = reset_control(f'natural-reset-{identity}', 'Restaurar imagens relacionadas')
        chart(reference,depth,'Entrada real · lacuna no final',limits,identity=identity,shared_reset=shared)
        chart(reviewed['reconstruction'],depth,'Reconstrução · lacunas naturais',limits,identity=identity,abstained=reviewed['abstained_mask'],shared_reset=shared)
        st.caption('Sem original conhecido na lacuna natural, não há MAE ou RMSE verificável. O sinal continua experimental e não calibrado. Trocar o limiar reutiliza as previsões. Fonte: Petrobras WAID / ANTILOPE-37 AMP09, revisão fixada no motor.')

st.divider()
with st.expander('Evidências, limites e fontes'):
    st.write('Na validação em ANTILOPE-37, OpenCV teve menor MAE e RMSE. Em BOTOROSA-47, a CNN teve MAE ligeiramente menor e RMSE ligeiramente maior. Não há ganho geral demonstrado, nem associação útil entre divergência e erro comprovada. O próximo treinamento e a calibração cabem ao JV.')
    st.markdown('[Fonte e licença: Petrobras WAID](https://github.com/petrobras/waid) · [Validação experimental](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/VALIDATION.md)')
    st.caption('Lacuna = valor ausente. Divergência = discordância entre previsões. Anomalia = desvio acústico local. São sinais diferentes. Protótipo de pesquisa, sem diagnóstico geológico. Execução em CPU e serviços gratuitos.')
