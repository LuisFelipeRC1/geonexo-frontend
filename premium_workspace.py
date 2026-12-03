"""Real Streamlit host for the premium component; Python remains the source of truth."""
from __future__ import annotations

import streamlit as st

import mvp_workspace as core
from copilot import answer as copilot_answer
from cylinder_preview import LAYERS, build_cylinder_figure
from frontend_premium.streamlit_component import geonexo_premium
from premium_bridge import component_snapshot

MODES={'complete':'Imagem original','simulated_gap':'Lacuna simulada','natural_gap':'Lacuna natural'}


@st.dialog('Importar CSV acústico')
def _import_dialog():
    if st.button('Fechar',key='premium-close-import'):
        st.session_state['premium_import_open']=False
        st.rerun()
    core.import_panel()


@st.dialog('Relatório do intervalo')
def _report_dialog(snapshot,ctx):
    core.report_dialog(snapshot,ctx)


@st.dialog('Prévia cilíndrica 3D · geometria esquemática',width='large')
def _cylinder_dialog(snapshot):
    st.markdown('''<div style="padding:14px 17px;border:1px solid #c8dfd3;border-radius:10px;background:linear-gradient(110deg,#eaf4ee,#f7faf8);color:#183b32">
      <div style="font-size:11px;letter-spacing:.09em;text-transform:uppercase;color:#36735a">GeoNexo · visualização espacial</div>
      <div style="font-size:20px;font-weight:700;margin:5px 0">Prévia cilíndrica 3D</div>
      <div style="font-size:13px;line-height:1.5">Medições reais do intervalo e estimativas aceitas sobre uma parede de poço esquemática. Explore as regiões em aberto, o sinal de risco e os alertas existentes.</div>
    </div>''',unsafe_allow_html=True)
    st.caption('Raio normalizado = 1. A altura foi ajustada apenas para visualização; o eixo vertical representa linhas do recorte e a volta do cilindro representa índices de amostra. Não são dimensões físicas, ângulos medidos, orientação ou estruturas geológicas.')
    layer=st.radio('Camada',LAYERS,horizontal=True,key='premium-cylinder-layer-'+snapshot['analysis_id'])
    left,right=st.columns([3,1])
    with left:
        alerts=st.checkbox('Mostrar alertas numerados',value=True,key='premium-cylinder-alerts-'+snapshot['analysis_id'])
    with right:
        if st.button('Restaurar visão',key='premium-cylinder-reset'):
            st.session_state['premium_cylinder_camera_reset']=st.session_state.get('premium_cylinder_camera_reset',0)+1
    figure=build_cylinder_figure(snapshot,layer,alerts)
    figure.update_layout(height=590)
    st.plotly_chart(figure,use_container_width=True,
                    key=f"premium-cylinder-chart-{snapshot['analysis_id']}-{st.session_state.get('premium_cylinder_camera_reset',0)}",
                    config={'scrollZoom':True,'displaylogo':False,'displayModeBar':True,
                            'toImageButtonOptions':{'format':'png','filename':'geonexo-cilindro-3d','scale':2}})
    if layer=='Regiões reconstruídas':
        st.caption('Azul: estimativas aceitas; amarelo: posições mantidas em aberto. As medições originais permanecem preservadas.')
    elif layer=='Incerteza do modelo':
        st.caption('A cor nas lacunas representa risk_db, erro absoluto esperado em dB. Não é probabilidade de erro.')
    else:
        st.caption('Textura: valores acústicos do intervalo, com medições originais e somente estimativas aceitas. Lacunas em aberto permanecem sem valor.')
    st.info('Leitura da visualização: a superfície representa a parede do poço em projeção esquemática. Arraste para girar, use a roda para aproximar e a barra do gráfico para exportar PNG. As cores indicam valores acústicos ou risco conforme a camada. Alertas são candidatos à revisão, sem diagnóstico automático.')
    if st.button('Voltar à visão 2D',key='premium-cylinder-close'):
        st.rerun()


def _intervals(ctx):
    well=ctx['well'];total=len(well.depth);intervals=[]
    for count in core._interval_counts(total):
        starts=dict.fromkeys([0,max(0,(total-count)//2),max(0,total-count)])
        intervals.extend(
            {'from':float(well.depth[start]),'to':float(well.depth[start+count-1]),'unit':''}
            for start in starts
        )
    return intervals


def _valid_active(event,snapshot,ctx):
    if event.get('analysis_id')!=snapshot['analysis_id']:
        return False
    parts=str(event.get('context_key','')).split('|')
    return len(parts)==5 and parts[0]==ctx['wid'] and parts[1]==ctx['source'] and parts[4]==snapshot['analysis_id']


def handle_event(event,snapshot,ctx):
    """Validate and apply at most one event; Streamlit reruns may repeat component values."""
    if not isinstance(event,dict) or not isinstance(event.get('payload'),dict):return False
    event_id=event.get('event_id')
    if not isinstance(event_id,str) or not event_id:return False
    seen=st.session_state.setdefault('premium_event_ids',[])
    if event_id in seen:return False
    seen.append(event_id)
    if len(seen)>100:del seen[:-100]
    kind=event.get('type');payload=event['payload']
    options=[*core.WELLS,*core._imports()]
    if kind=='select_well' and event.get('analysis_id') is None:
        wid=payload.get('well_id')
        if wid not in options:return False
        st.session_state['mvp_pending_well']=wid
        st.session_state['mvp_pending_mode']='Lacuna simulada'
        return True
    if kind=='select_file' and event.get('analysis_id') is None:
        source=payload.get('source_file')
        if source not in core._source_options(ctx['wid']):return False
        st.session_state['mvp_pending_source']=source
        st.session_state['mvp_pending_mode']='Lacuna natural' if source=='AMP09' else 'Lacuna simulada'
        return True
    if kind=='select_interval' and event.get('analysis_id') is None:
        interval=payload.get('interval')
        if not isinstance(interval,dict):return False
        target=next((i for i in _intervals(ctx) if i['from']==interval.get('from') and i['to']==interval.get('to')),None)
        if target is None:return False
        depth=ctx['well'].depth
        start=next(i for i,d in enumerate(depth) if float(d)==target['from'])
        end=next(i for i,d in enumerate(depth[start:],start) if float(d)==target['to'])
        st.session_state['premium_pending_interval']={'count':end-start+1,'start':start}
        return True
    if kind=='import_csv' and event.get('analysis_id') is None:
        st.session_state['premium_import_open']=True
        return True
    if kind=='run_analysis':
        parts=str(event.get('context_key','')).split('|')
        if event.get('analysis_id') is not None or len(parts)!=5 or parts[0]!=ctx['wid'] or parts[1]!=ctx['source']:
            return False
        requested=payload.get('analysis_mode')
        if requested is not None:
            if requested not in MODES:return False
            st.session_state['mvp_pending_mode']=MODES[requested]
            st.session_state['premium_autorun']=True
        else:
            core._run_analysis(ctx)
        return True
    if not _valid_active(event,snapshot,ctx):return False
    if kind=='open_cylinder_preview':
        if snapshot.get('source_revision') is None or snapshot.get('risk_db') is None or not snapshot.get('reconstruction_performed'):
            return False
        st.session_state['premium_cylinder_open']=snapshot['analysis_id']
        return True
    if kind=='change_policy':
        policy=payload.get('policy_id')
        presets=snapshot.get('recommended_thresholds') or {}
        if policy not in presets:return False
        st.session_state['mvp_threshold']=float(presets[policy])
        return True
    candidates={str(item['region_id']):item for item in snapshot['candidates']}
    region=str(payload.get('region_id') or payload.get('selected_region_id') or '')
    if kind=='select_region':
        if region not in candidates:return False
        st.session_state['mvp_focus']=candidates[region]['region_id']
        return True
    if kind in ('save_note','review_region'):
        if region not in candidates:return False
        notes=st.session_state.setdefault('mvp_notes',{}).setdefault(ctx['key'],{})
        note=notes.setdefault(candidates[region]['region_id'],{})
        if kind=='save_note':
            value=payload.get('note')
            if not isinstance(value,str) or len(value)>2000:return False
            note['observation']=value
        else:
            state=payload.get('state')
            if state not in ('approved','open','pending'):return False
            note['status']={'approved':'Revisado','open':'Em aberto','pending':'Pendente'}[state]
        return True
    if kind=='ask_copilot':
        question=payload.get('question')
        if not isinstance(question,str) or not question.strip() or len(question)>1000:return False
        if region and region not in candidates:return False
        selected=candidates[region]['region_id'] if region else None
        response=copilot_answer(snapshot,question,selected)
        st.session_state.setdefault('premium_copilot',{})[snapshot['analysis_id']]=response
        return True
    if kind=='include_copilot_in_report':
        response=st.session_state.get('premium_copilot',{}).get(snapshot['analysis_id'])
        if not response:return False
        st.session_state['mvp_report_selection_'+snapshot['analysis_id']]={'text':response['answer'],'origin':response['origin']}
        return True
    if kind=='export_report':
        if payload.get('analysis_id')!=snapshot['analysis_id']:return False
        st.session_state['mvp_report_open']=True
        return True
    return False


def run():
    st.markdown('<style>[data-testid="stSidebar"],header[data-testid="stHeader"]{display:none}.st-key-premium-hidden-toolbar{display:none}.block-container{max-width:1600px;padding:0.5rem 1rem 2rem}</style>',unsafe_allow_html=True)
    st.session_state.setdefault('mvp_mode','Lacuna simulada')
    st.session_state.setdefault('mvp_count',240)
    pending_interval=st.session_state.pop('premium_pending_interval',None)
    if pending_interval:
        st.session_state['mvp_count']=pending_interval['count']
        st.session_state['mvp_interval']='Personalizado'
        st.session_state['mvp_start']=pending_interval['start']
    with st.container(key='premium-hidden-toolbar'):
        ctx=core.toolbar()
    requested_run=st.session_state.pop('premium_autorun',False)
    auto_keys=st.session_state.setdefault('premium_auto_started',set())
    auto_eligible=ctx['mode']=='Lacuna simulada' or (ctx['mode']=='Lacuna natural' and ctx['source']=='AMP09')
    if requested_run or (auto_eligible and ctx['key'] not in auto_keys):
        auto_keys.add(ctx['key'])
        core._run_analysis(ctx)
    snapshot,saved,_=core._current(ctx)
    notes=st.session_state.setdefault('mvp_notes',{}).setdefault(ctx['key'],{})
    response=st.session_state.get('premium_copilot',{}).get(snapshot['analysis_id'])
    view=component_snapshot(snapshot,ctx,saved,notes,response)
    options=[*core.WELLS,*core._imports()]
    files={wid:core._source_options(wid) for wid in options}
    intervals={f"{ctx['wid']}|{ctx['source']}":_intervals(ctx)}
    event=geonexo_premium(view,options,files,intervals,key='premium-'+ctx['key'])
    if handle_event(event,snapshot,ctx):st.rerun()
    if st.session_state.get('premium_import_open'):_import_dialog()
    if st.session_state.get('mvp_report_open'):_report_dialog(snapshot,ctx)
    if st.session_state.pop('premium_cylinder_open',None)==snapshot['analysis_id']:_cylinder_dialog(snapshot)
