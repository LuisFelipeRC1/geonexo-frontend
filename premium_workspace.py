"""Real Streamlit host for the premium component; Python remains the source of truth."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
import streamlit as st

import mvp_workspace as core
from copilot import _setting, answer as copilot_answer, provider_identity
from cylinder_preview import LAYERS, build_cylinder_figure
from frontend_premium.streamlit_component import geonexo_premium
from premium_bridge import component_snapshot

MODES={'complete':'Imagem original','simulated_gap':'Lacuna simulada','natural_gap':'Lacuna natural'}
COPILOT_EXECUTOR=ThreadPoolExecutor(max_workers=2,thread_name_prefix='geonexo-copilot')


def _collect_copilot_jobs():
    """Move finished responses into their question turns on the Streamlit thread."""
    jobs=st.session_state.setdefault('premium_copilot_jobs',{})
    histories=st.session_state.setdefault('premium_copilot_history',{})
    for analysis_id,job in list(jobs.items()):
        if not job['future'].done():continue
        turn=next((item for item in histories.get(analysis_id,[]) if item['request_id']==job['request_id']),None)
        try:
            response=job['future'].result()
        except Exception:
            response=None
            if turn is not None:turn['error']='Não foi possível concluir esta pergunta. Tente novamente.'
        if response is not None and turn is not None:
            turn['response']=response
            st.session_state.setdefault('premium_copilot',{})[analysis_id]=response
        elif turn is not None and not turn['error']:
            turn['error']='A resposta veio vazia. Tente novamente.'
        del jobs[analysis_id]


@st.dialog('Importar CSV acústico')
def _import_dialog():
    if st.button('Fechar',key='premium-close-import'):
        st.session_state['premium_import_open']=False
        st.rerun()
    core.import_panel()


@st.dialog('Relatório do intervalo')
def _report_dialog(snapshot,ctx):
    core.report_dialog(snapshot,ctx)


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
    if kind=='set_cylinder_view':
        if snapshot.get('source_revision') is None or snapshot.get('risk_db') is None or not snapshot.get('reconstruction_performed'):
            return False
        view=payload.get('view')
        if view not in ('2d','3d'):return False
        layer=payload.get('layer','Textura acústica')
        alerts=payload.get('alerts',True)
        if layer not in LAYERS or not isinstance(alerts,bool):return False
        st.session_state['premium_cylinder_view']={
            'analysis_id':snapshot['analysis_id'],'view':view,'layer':layer,'alerts':alerts,
        }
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
    if kind in ('ask_copilot','poll_copilot'):
        question=payload.get('question')
        if kind=='poll_copilot' and question is None:return False
        if not isinstance(question,str) or not question.strip() or len(question)>1000:return False
        if region and region not in candidates:return False
        request_id=payload.get('request_id') or event_id
        if not isinstance(request_id,str) or not request_id or len(request_id)>100:return False
        history=st.session_state.setdefault('premium_copilot_history',{}).setdefault(snapshot['analysis_id'],[])
        if any(item['request_id']==request_id for item in history):return False
        jobs=st.session_state.setdefault('premium_copilot_jobs',{})
        if snapshot['analysis_id'] in jobs:return False
        selected=candidates[region]['region_id'] if region else None
        identity=provider_identity(snapshot)
        provider=identity['provider'].casefold()
        key_name='GROQ_API_KEY' if provider=='groq' else 'GEMINI_API_KEY'
        api_key=_setting(key_name,'') if identity['external_allowed'] else ''
        history.append({'request_id':request_id,'question':question.strip(),'response':None,'error':None})
        del history[:-8]
        jobs[snapshot['analysis_id']]={
            'request_id':request_id,
            'future':COPILOT_EXECUTOR.submit(copilot_answer,snapshot,question.strip(),selected,
                                             api_key,identity['model'],None,provider),
        }
        return True
    if kind=='include_copilot_in_report':
        request_id=payload.get('request_id')
        history=st.session_state.get('premium_copilot_history',{}).get(snapshot['analysis_id'],[])
        response=next((item['response'] for item in history if item['request_id']==request_id),None) if request_id else st.session_state.get('premium_copilot',{}).get(snapshot['analysis_id'])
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
    _collect_copilot_jobs()
    notes=st.session_state.setdefault('mvp_notes',{}).setdefault(ctx['key'],{})
    response=st.session_state.get('premium_copilot',{}).get(snapshot['analysis_id'])
    history=st.session_state.get('premium_copilot_history',{}).get(snapshot['analysis_id'],[])
    pending=snapshot['analysis_id'] in st.session_state.get('premium_copilot_jobs',{})
    view=component_snapshot(snapshot,ctx,saved,notes,response,history,pending)
    cylinder=st.session_state.get('premium_cylinder_view')
    if cylinder and cylinder['analysis_id']==snapshot['analysis_id'] and cylinder['view']=='3d':
        figure=build_cylinder_figure(snapshot,cylinder['layer'],cylinder['alerts'])
        view['cylinder_preview']={
            'figure':json.loads(figure.to_json()),'layer':cylinder['layer'],'alerts':cylinder['alerts'],
        }
    options=[*core.WELLS,*core._imports()]
    files={wid:core._source_options(wid) for wid in options}
    intervals={f"{ctx['wid']}|{ctx['source']}":_intervals(ctx)}
    event=geonexo_premium(view,options,files,intervals,key='premium-'+ctx['key'])
    changed=handle_event(event,snapshot,ctx)
    # The component already keeps the pending question visible and polls for the
    # result. A second immediate rerun remounts its iframe during the request.
    if changed and event['type'] not in ('ask_copilot','poll_copilot'):st.rerun()
    if st.session_state.get('premium_import_open'):_import_dialog()
    if st.session_state.get('mvp_report_open'):_report_dialog(snapshot,ctx)
