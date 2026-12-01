from __future__ import annotations

import json
import numpy as np
import streamlit as st
from geonexo.data import WELLS
from geonexo.inspection import audit_catalog
from geonexo.lab_metrics import policy_metrics
from geonexo_comparison import comparison_figure, image_figure,method_comparison_figure
from station_presentation import station_modes,station_figure
from analysis_record import create_snapshot,metadata_json,candidates_csv,matrix_csv,matrix_npz,store_snapshot
from runtime import cached_well,cached_raw,cached_lab,active_model,model_config,cached_model
from ui_common import theme,quality,contrast_controls,reset_control,PLOT_CONFIG,ROLES,MASKS,CATEGORIES,LIMITATIONS
from ui_validation import display_metrics
from copilot import answer as copilot_answer,public_evidence,local_answer

st.set_page_config(page_title='GeoNexo · Inspeção acústica',page_icon='◈',layout='wide')
theme()
MODULES=['Visão geral','Acervo de poços','Estação de análise','Central de revisão','Relatórios','Validação de modelos','Configurações e governança']
st.session_state.setdefault('records',{})
st.session_state.setdefault('notes',{})
st.session_state.setdefault('context',{'well_id':'tatu22','natural':False,'start':0,'count':64})


def navigate(module,well_id=None,natural=False,analysis_id=None):
    st.session_state['module']=module
    if analysis_id is not None:
        st.session_state['selected_analysis']=analysis_id
        st.session_state['inspection-selection-'+module]=analysis_id
    if well_id:
        st.session_state['context']={'well_id':well_id,'natural':natural,'start':0,'count':64}
        for key in ['well-control','source-control','interval-picker','technical-count','technical-start']:
            st.session_state.pop(key,None)
        st.session_state.pop('controls-source',None)


def header(title,subtitle):
    st.markdown('<div class="kicker">GEONEXO / AMBIENTE DE TRABALHO</div>',unsafe_allow_html=True)
    st.title(title);st.caption(subtitle)


def get_model():
    try:
        with st.spinner('Preparando o modelo em CPU…'):
            model,metadata,sha,lock=active_model()
        st.session_state['active_metadata']={'version':metadata.get('artifact_version','CNN'),'sha':sha,
            'architecture':metadata.get('architecture'),'repo':model_config()[0]}
        return model,metadata,sha,lock
    except Exception as exc:
        st.error('Modelo indisponível. A inspeção das medições continua disponível. Verifique a revisão e a compatibilidade do artefato em Configurações e governança.')
        with st.expander('Detalhes técnicos'):st.code(str(exc))
        return None


def custom_interval():
    st.session_state['interval-picker']='Personalizado'


def jump_depth(depth,count):
    st.session_state['technical-start']=min(int(np.searchsorted(depth,st.session_state['target-depth'])),len(depth)-count)
    custom_interval()


def context_controls():
    current=st.session_state['context']
    a,b,c,d=st.columns([1.5,1.7,2.6,1])
    wid=a.selectbox('Poço',list(WELLS),index=list(WELLS).index(current['well_id']),format_func=lambda k:WELLS[k][0],key='well-control')
    files=['AMP00']+(['AMP09'] if wid=='antilope37' else [])
    if st.session_state.get('source-control') not in [None,*files]:st.session_state.pop('source-control',None)
    source=b.selectbox('Arquivo acústico',files,index=int(current['natural'] and wid=='antilope37'),
        format_func=lambda k:'AMP09 · lacuna conhecida' if k=='AMP09' else 'AMP00 · amostra inicial',key='source-control')
    natural=source=='AMP09'
    signature=(wid,natural)
    if st.session_state.get('controls-source')!=signature:
        for key in ['interval-picker','technical-count','technical-start','target-depth']:
            st.session_state.pop(key,None)
        st.session_state['controls-source']=signature
    try:
        well=cached_well(wid,natural)
    except Exception as exc:
        st.error('Não foi possível abrir os dados WAID. Verifique a conexão e tente novamente.')
        with st.expander('Detalhes técnicos'):st.code(str(exc))
        st.stop()
    same=wid==current['well_id'] and natural==current['natural']
    with d:
        st.markdown('<div style="height:28px"></div>',unsafe_allow_html=True)
        with st.popover('Ajustar',use_container_width=True):
            st.caption('Configurações avançadas do intervalo')
            count=st.selectbox('Quantidade de linhas',[32,64],index=int(current['count']==64) if same else 1,key='technical-count')
            custom=st.number_input('Primeira linha local',0,len(well.depth)-count,min(current['start'],len(well.depth)-count) if same else 0,
                key='technical-start',on_change=custom_interval)
            st.number_input('Posicionar intervalo em DEPTH',float(well.depth[0]),float(well.depth[-1]),float(well.depth[min(current['start'],len(well.depth)-1)]) if same else float(well.depth[0]),format='%.5f',key='target-depth')
            st.button('Localizar profundidade',on_click=jump_depth,args=(well.depth,count))
    starts={'Início':0,'Centro':(len(well.depth)-count)//2,'Final':len(well.depth)-count,'Personalizado':custom}
    preferred=next((k for k,v in starts.items() if same and v==current['start']),'Início')
    def interval_label(key):
        first=starts[key];last=first+count-1
        gaps=' · inclui lacuna' if natural and last>=62 else ''
        return f'{key} · {well.depth[first]:.3f}–{well.depth[last]:.3f}{gaps}'
    interval=c.selectbox('Intervalo analisado',list(starts),index=list(starts).index(preferred),format_func=interval_label,key='interval-picker')
    cfg={'well_id':wid,'natural':natural,'start':starts[interval],'count':count}
    st.session_state['context']=cfg
    source_file='antilope37_AMP09.csv · últimas 64 linhas' if natural else wid+'_AMP00.csv · primeiras 240 linhas'
    original=well.values[cfg['start']:cfg['start']+count];depth=well.depth[cfg['start']:cfg['start']+count]
    st.markdown(f'<div class="context context-compact"><b>{well.well_name} / {source}</b><span>DEPTH {depth[0]:.5f}–{depth[-1]:.5f} · {len(depth)} × {original.shape[1]} · Petrobras WAID</span></div>',unsafe_allow_html=True)
    return cfg,well,original,depth,source_file


def remember(snapshot):
    records=st.session_state['records'];aid=snapshot['analysis_id']
    if not store_snapshot(records,st.session_state['notes'],snapshot):
        st.warning('As seis inspeções da sessão possuem revisões salvas. Exporte e remova uma delas em Relatórios antes de registrar outro intervalo. Nenhuma observação foi descartada.')
        st.button('Abrir relatórios da sessão',on_click=navigate,args=('Relatórios',))
        st.stop()
    st.session_state['selected_analysis']=aid
    return snapshot


def snapshot_selector():
    records=st.session_state['records']
    if not records:
        st.info('Nenhuma inspeção registrada nesta sessão. Abra um intervalo na Estação de análise.')
        st.button('Abrir estação',on_click=navigate,args=('Estação de análise',))
        return None
    keys=list(records)[::-1]
    preferred=st.session_state.get('selected_analysis',keys[0])
    selector_key='inspection-selection-'+st.session_state['module']
    if st.session_state.get(selector_key) not in [None,*keys]:st.session_state.pop(selector_key,None)
    aid=st.selectbox('Inspeção da sessão',keys,index=keys.index(preferred) if preferred in keys else 0,key=selector_key,
        format_func=lambda k:f"{records[k]['well_name']} · {records[k]['source_file']} · {k[:8]}")
    st.caption('Até seis inspeções na memória da sessão. A sessão não é um histórico persistente; exporte os resultados e as observações.')
    st.session_state['selected_analysis']=aid
    return records[aid]


def overview():
    header('Visão geral','Central de operações e qualidade dos dados disponíveis')
    audit=audit_catalog();cols=st.columns(4)
    for col,label,value in zip(cols,['Poços no catálogo','Arquivos AMP auditados','Linhas auditadas','Amostras ausentes auditadas'],[5,audit['files_audited'],f"{audit['rows_audited']:,}",audit['missing_audited']]):col.metric(label,value)
    st.caption(f"Auditoria dos cinco poços WAID na revisão {audit['revision'][:12]}. Estes totais descrevem arquivos examinados, não dados integralmente carregados no aplicativo.")
    a,b=st.columns([1.5,1])
    with a:
        st.subheader('Acesso ao ambiente de inspeção')
        st.write('O acervo oferece amostras iniciais de 240 × 180 por poço e um intervalo terminal de 64 × 180 de ANTILOPE-37. A estação abre de 32 a 64 linhas por vez.')
        actions=st.columns(2)
        actions[0].button('Abrir um poço',on_click=navigate,args=('Acervo de poços',),use_container_width=True)
        actions[1].button('Iniciar inspeção',on_click=navigate,args=('Estação de análise',),type='primary',use_container_width=True)
        actions[0].button('Consultar revisão',on_click=navigate,args=('Central de revisão',),use_container_width=True)
        actions[1].button('Avaliar modelos',on_click=navigate,args=('Validação de modelos',),use_container_width=True)
    with b:
        with st.container(border=True):
            st.subheader('Informação ausente identificada')
            st.write('ANTILOPE-37 · AMP09')
            st.caption('360 amostras ausentes nas duas últimas linhas. Sem referência verdadeira na lacuna.')
            st.button('Inspecionar lacuna natural',on_click=navigate,args=('Estação de análise','antilope37',True),use_container_width=True)
    st.divider()
    a,b,c=st.columns(3)
    a.metric('Inspeções na sessão',len(st.session_state['records']))
    b.metric('Recortes disponíveis',6)
    active=st.session_state.get('active_metadata')
    c.metric('Modelo carregado',active['version'] if active else 'Sob demanda')
    st.caption(('Revisão ativa: '+active['sha']) if active else 'Modelo configurado: LuisFelipeRC/geonexo-models · revisão '+model_config()[1]+'. A versão efetiva é identificada após carregar os pesos.')
    if st.session_state['records']:
        st.dataframe([{'Análise':r['analysis_id'],'Poço':r['well_name'],'Arquivo':r['source_file'],'Amostras ausentes':r['integrity']['missing'],'Modelo':(r['model'] or {}).get('version','Não executado')} for r in st.session_state['records'].values()],hide_index=True,use_container_width=True)
    st.caption('Disponibilidade dos dados: catálogo auditado incorporado; download dos recortes verificado ao abri-los. Benefícios de produtividade e economia ainda não foram validados em uso operacional.')


def catalog_page():
    header('Acervo de poços','Catálogo auditado e recortes disponíveis para processamento')
    audit=audit_catalog();a,b=st.columns([2,1])
    query=a.text_input('Pesquisar poço',placeholder='Nome ou identificador')
    missing=b.selectbox('Ausência na auditoria',['Todos','Com ausência','Sem ausência'])
    selected=[w for w in audit['wells'] if query.casefold() in (w['well_id']+w['well_name']).casefold()
        and (missing=='Todos' or (w['missing_audited']>0)==(missing=='Com ausência'))]
    if not selected:st.info('Nenhum poço corresponde aos filtros.');return
    st.dataframe([{'Poço':w['well_name'],'Arquivos auditados':w['files_audited'],'Linhas auditadas':w['rows_audited'],'Ausentes auditadas':w['missing_audited'],'Recorte disponível':'240 × 180 · AMP00','Fonte':'Petrobras WAID','Papel no v1':ROLES[w['well_id']]} for w in selected],hide_index=True,use_container_width=True)
    wid=st.selectbox('Poço do acervo',[w['well_id'] for w in selected],format_func=lambda k:WELLS[k][0])
    record=next(w for w in selected if w['well_id']==wid)
    with st.expander('Arquivos associados e escopo'):
        st.write(', '.join(record['files']))
        st.caption('Arquivos auditados não estão integralmente carregados nem disponíveis para processamento completo nesta versão. A revisão identifica a fonte; não é uma data de aquisição.')
        st.code(audit['revision'])
    if st.button('Carregar metadados do recorte'):
        try:
            well=cached_well(wid)
            st.write(f'DEPTH {well.depth[0]:.5f}–{well.depth[-1]:.5f} · {well.values.shape[0]} × {well.values.shape[1]} · {well.values.size:,} amostras carregadas.')
            st.caption('Amostra inicial completa, sem lacunas naturais; não é toda a extensão do poço.')
        except Exception as exc:st.error(f'Falha ao carregar o recorte: {exc}')
    st.button('Iniciar inspeção deste poço',on_click=navigate,args=('Estação de análise',wid),type='primary')
    if wid=='antilope37':st.button('Abrir recorte natural AMP09',on_click=navigate,args=('Estação de análise',wid,True))


def station_page():
    header('Estação de análise','Inspeção do intervalo e revisão especializada')
    cfg,well,original,depth,source_file=context_controls()
    missing=int(np.sum(~np.isfinite(original)))
    base=f"{cfg['well_id']}-{cfg['natural']}-{cfg['start']}-{cfg['count']}"
    requested=bool(missing and st.session_state.get('run-'+base))
    if missing and not requested:
        a,b=st.columns([4,1.2])
        a.caption(f'{missing} amostras sem medição no intervalo. As lacunas estão destacadas; execute a reconstrução para inspecionar estimativas.')
        if b.button('Executar reconstrução',type='primary'):
            st.session_state['run-'+base]=True
            requested=True
    raw=reviewed=model_info=None
    state='complete' if not missing else ('reconstructed' if requested else 'missing')
    tools=st.columns([2,1])
    with tools[0].popover('Visualização e parâmetros'):
        mode=st.selectbox('Camada de inspeção',station_modes(bool(missing),requested),key='station-layer-'+base+'-'+state)
        limits,colors=contrast_controls(original)
        threshold=.08
        if requested:
            policy=st.radio('Política de revisão',['Mais revisão','Maior cobertura','Limiar manual'],horizontal=True)
            threshold={'Mais revisão':.08,'Maior cobertura':.20}.get(policy,.08)
            if policy=='Limiar manual':threshold=st.slider('Limiar do sinal experimental',0.,.30,.08,.005)
    if requested:
        bundle=get_model()
        if bundle:
            model,meta,sha,lock=bundle
            try:
                with st.spinner('Reconstruindo o intervalo em CPU…'):
                    raw=cached_raw(sha,cfg['well_id'],cfg['natural'],cfg['start'],cfg['count'],well,model,lock)
                from geonexo.service import review_lab_result
                reviewed=review_lab_result({'masked':raw['original'],'model':raw['reconstruction'],'uncertainty_score':raw['uncertainty_score']},threshold)
                model_info=st.session_state['active_metadata'].copy()
            except Exception as exc:st.error(f'Falha na reconstrução. Medições originais preservadas: {exc}')
        if raw is None:mode='Lacunas na fonte'
    snapshot=remember(create_snapshot(well,original,depth,cfg['start'],source_file,raw,reviewed,model_info,
        {'threshold':threshold if raw else None,'seed':7,'mc_samples':8 if raw else 0,'natural':cfg['natural']},limits,colors))
    quality(snapshot['integrity'],compact=True)
    if not missing:
        st.caption('Intervalo completo · nenhuma reconstrução necessária · medições preservadas. Investigue regiões atípicas ou exporte a inspeção.')
    elif raw:
        stats=snapshot['integrity']
        st.caption(f"Reconstrução concluída · {stats['accepted']} estimativas mantidas / {missing} ausentes · {stats['open']} em aberto. Revise as regiões sinalizadas; sem referência verdadeira, não há métricas de erro.")
    with tools[1]:rev=reset_control('station-reset-'+base)
    revision=base+'-'+rev
    fig=station_figure(snapshot,mode,revision)
    st.plotly_chart(fig,use_container_width=True,key='station-'+revision+'-'+mode,config=PLOT_CONFIG)
    if missing:
        st.caption('Violeta: ausência na fonte · Âmbar: estimativa retirada · Escuro: sem valor. Cobertura não é precisão.'
            + (' Modelo '+model_info['version']+' / '+model_info['sha'][:12] if model_info else ' Reconstrução ainda não executada.'))
    a,b=st.columns(2)
    a.button('Revisar regiões deste intervalo' if missing else 'Investigar regiões atípicas',on_click=navigate,args=('Central de revisão',),kwargs={'analysis_id':snapshot['analysis_id']},use_container_width=True)
    b.button('Exportar análise',on_click=navigate,args=('Relatórios',),kwargs={'analysis_id':snapshot['analysis_id']},use_container_width=True)


def review_page():
    header('Central de revisão','Regiões candidatas, decisões e observações do especialista')
    snapshot=snapshot_selector()
    if snapshot is None:return
    aid=snapshot['analysis_id'];notes=st.session_state['notes'].setdefault(aid,{})
    a,b=st.columns(2)
    category=a.selectbox('Categoria',['Todas',*CATEGORIES.values()])
    status=b.selectbox('Situação',['Todas','Pendente','Revisado'])
    items=[i for i in snapshot['candidates'] if (category=='Todas' or CATEGORIES[i['category']]==category)
           and (status=='Todas' or notes.get(i['region_id'],{}).get('status','Pendente')==status)]
    st.caption('Decisões e observações existem somente nesta sessão. Não alteram a matriz nem convertem estimativas em medições.')
    if not items:st.info('Nenhuma região corresponde aos filtros.');return
    st.dataframe([{'Região':i['label'],'Poço':snapshot['well_name'],'Categoria':CATEGORIES[i['category']],'DEPTH inicial':i['depth_from'],'DEPTH final':i['depth_to'],'Amostras':f"{i['azimuth_from']}–{i['azimuth_to']}",'Escore':round(i['score'],4) if i['score'] is not None else None,'Situação':notes.get(i['region_id'],{}).get('status','Pendente')} for i in items],hide_index=True,use_container_width=True)
    candidates=[i['region_id'] for i in items]
    focus_key='review-region-'+aid
    if st.session_state.get(focus_key) not in candidates:st.session_state[focus_key]=candidates[0]
    rid=st.selectbox('Localizar região',candidates,key=focus_key,format_func=lambda k:next(i['label']+' · '+CATEGORIES[i['category']] for i in items if i['region_id']==k))
    item=next(i for i in items if i['region_id']==rid)
    st.write(item['message'])
    reset=reset_control('review-reset-'+aid+'-'+rid,'Restaurar imagens relacionadas')
    focus=item if reset=='0' else None
    rev=aid+rid+reset
    # Markers retain the complete queue order, regardless of table filters.
    original=snapshot['original'];related=snapshot['anomaly_score'] if item['category']=='local_deviation' else np.where(~np.isfinite(original) if item['category']=='missing' else snapshot['abstained_mask'],1.,np.nan)
    left=image_figure(original,snapshot['depth'],'Original · região selecionada',snapshot['limits'],revision=rev,focus=focus,alerts=snapshot['candidates'])
    right=image_figure(related,snapshot['depth'],CATEGORIES[item['category']],limits=None if item['category']=='local_deviation' else (0,1),unit='Sinal relativo' if item['category']=='local_deviation' else 'Máscara · 1 = categoria',revision=rev,focus=focus,alerts=snapshot['candidates'])
    a,b=st.columns(2)
    a.plotly_chart(left,use_container_width=True,key='review-left-'+rev,config=PLOT_CONFIG)
    b.plotly_chart(right,use_container_width=True,key='review-right-'+rev,config=PLOT_CONFIG)
    prior=notes.get(rid,{})
    with st.form('note-'+aid+'-'+rid):
        state=st.selectbox('Situação da revisão',['Pendente','Revisado'],index=int(prior.get('status')=='Revisado'))
        observation=st.text_area('Observação',prior.get('observation',''),max_chars=4000)
        decision=st.text_area('Decisão manual',prior.get('decision',''),max_chars=2000)
        if st.form_submit_button('Salvar revisão na sessão',type='primary'):
            notes[rid]={'status':state,'observation':observation,'decision':decision}
            st.success('Revisão salva nesta sessão. Exporte para preservar o registro.')
    st.download_button('Exportar fila e observações · CSV',candidates_csv(snapshot,notes),f'geonexo-{aid}-revisao.csv','text/csv')
    with st.expander('GeoNexo Copilot · síntese e perguntas'):
        evidence=public_evidence(snapshot)
        if evidence:
            st.caption(local_answer(evidence,selected_id=rid)['answer'])
            st.caption('Síntese automática local · indicadores do intervalo selecionado. Gemini usa somente dados públicos WAID, sem matrizes ou observações.')
            prompt=st.text_input('Pergunte sobre esta inspeção',key='copilot-question-'+aid,
                placeholder='O que revisar primeiro?')
            quick=st.columns(3)
            questions=['Resumir o poço','O que revisar primeiro?',f'Por que {item["label"]} foi sinalizada?']
            asked=next((question for col,question in zip(quick,questions) if col.button(question,key='copilot-'+aid+'-'+question)),None)
            if st.button('Enviar pergunta',key='copilot-send-'+aid) and prompt.strip():asked=prompt.strip()
            if asked:
                response=copilot_answer(snapshot,asked,rid)
                st.session_state['copilot-response-'+aid]=response
                st.session_state.setdefault('copilot-history-'+aid,[]).append({'question':asked,'response':response})
                st.session_state['copilot-history-'+aid]=st.session_state['copilot-history-'+aid][-6:]
            response=st.session_state.get('copilot-response-'+aid)
            if response:
                for turn in st.session_state.get('copilot-history-'+aid,[]):
                    st.markdown('**Pergunta:** '+turn['question'])
                    st.write(turn['response']['answer']);st.caption('Origem: '+turn['response']['origin'])
                    if turn['response'].get('fallback_reason'):
                        st.caption('Motivo do fallback: '+turn['response']['fallback_reason'])
                focus_label=next((i['label'] for i in items if i['region_id']==response['focus_region']),None)
                if focus_label and st.button('Localizar '+focus_label,key='copilot-focus-'+aid):
                    st.session_state[focus_key]=response['focus_region'];st.rerun()
                if st.button('Usar síntese revisada no relatório',key='copilot-report-'+aid):
                    st.session_state['copilot-report-selection-'+aid]={'text':response['answer'],'origin':response['origin']}
                    st.success('Síntese selecionada para o relatório desta inspeção.')
        else:st.info('Fonte não autorizada para envio externo. Use a revisão e os indicadores locais.')


def reports_page():
    header('Relatórios','Exportações da análise efetivamente realizada, com procedência e versão')
    snapshot=snapshot_selector()
    if snapshot is None:return
    aid=snapshot['analysis_id'];notes=st.session_state['notes'].get(aid,{})
    quality(snapshot['integrity'])
    st.write(f"{snapshot['well_name']} · {snapshot['source_file']} · análise {aid}")
    st.caption(f"Criada em {snapshot['created_utc']} (UTC). As observações exportadas refletem o estado atual desta sessão.")
    copilot=st.session_state.get('copilot-report-selection-'+aid)
    if copilot:st.caption('Parecer do Copilot selecionado para este relatório · '+copilot['origin']+': '+copilot['text'])
    a,b=st.columns(2)
    a.download_button('Metadados e observações · JSON',metadata_json(snapshot,notes),f'geonexo-{aid}.json','application/json',use_container_width=True)
    b.download_button('Regiões candidatas · CSV',candidates_csv(snapshot,notes),f'geonexo-{aid}-revisao.csv','text/csv',use_container_width=True)
    if st.button('Preparar relatório PDF e matrizes',type='primary'):
        try:
            from reporting import report_pdf,image_png
            with st.spinner('Preparando os arquivos desta análise…'):
                st.session_state['exports']={'analysis_id':aid,'note_hash':json.dumps(notes,sort_keys=True),
                    'copilot_hash':json.dumps(copilot,sort_keys=True),'pdf':report_pdf(snapshot,notes,copilot),'csv':matrix_csv(snapshot),'npz':matrix_npz(snapshot),
                    'original_png':image_png(snapshot,'original'),'output_png':image_png(snapshot,'reconstruction',True)}
        except Exception as exc:st.error(f'Não foi possível gerar os arquivos. JSON e fila CSV continuam disponíveis: {exc}')
    bundle=st.session_state.get('exports')
    if bundle and bundle['analysis_id']==aid and bundle['note_hash']==json.dumps(notes,sort_keys=True) and bundle.get('copilot_hash')==json.dumps(copilot,sort_keys=True):
        st.download_button('Baixar relatório de inspeção assistida · PDF',bundle['pdf'],f'geonexo-{aid}.pdf','application/pdf',type='primary')
        a,b=st.columns(2)
        a.download_button('Matrizes e estados · CSV',bundle['csv'],f'geonexo-{aid}-matrizes.csv','text/csv')
        b.download_button('Matrizes e máscaras · NPZ',bundle['npz'],f'geonexo-{aid}.npz','application/octet-stream')
        a.download_button('Imagem original · PNG',bundle['original_png'],f'geonexo-{aid}-original.png','image/png')
        b.download_button('Resultado revisado · PNG',bundle['output_png'],f'geonexo-{aid}-resultado.png','image/png')
    st.caption('CSV/NPZ preservam valores medidos, estimados e ausentes; PNG/PDF são visualizações. Os originais da fonte não são sobrescritos. O relatório não é um laudo geológico certificado.')
    with st.expander('Gerenciar memória da sessão'):
        st.caption('Remover esta inspeção também remove suas observações desta sessão. Exporte os arquivos antes de remover. Nenhum arquivo de origem é alterado.')
        if st.button('Remover esta inspeção da sessão'):
            st.session_state['records'].pop(aid,None)
            st.session_state['notes'].pop(aid,None)
            st.session_state.pop('exports',None)
            st.session_state.pop('selected_analysis',None)
            st.rerun()


def validation_page():
    header('Validação de modelos','Experimentos controlados com referência verdadeira e comparação entre métodos')
    cfg,well,reference,depth,source_file=context_controls()
    if cfg['natural']:st.info('A máscara artificial será aplicada somente às medições conhecidas; lacunas naturais continuam separadas.')
    a,b=st.columns(2)
    kind=a.selectbox('Formato da máscara',list(MASKS),format_func=MASKS.get)
    fraction=b.slider('Fração solicitada (%)',5,40,18)/100
    with st.expander('Parâmetros do experimento'):
        seed=st.number_input('Semente',0,10000,7)
    settings=(cfg['well_id'],cfg['natural'],cfg['start'],cfg['count'],kind,fraction,int(seed),model_config()[1])
    if st.button('Executar experimento',type='primary'):
        bundle=get_model()
        if bundle:
            model,meta,sha,lock=bundle
            try:
                with st.spinner('Calculando reconstruções e métricas…'):
                    lab=cached_lab(sha,cfg['well_id']+str(cfg['natural']),cfg['start'],cfg['count'],kind,fraction,int(seed),well,model,lock)
                st.session_state['experiment']={'settings':settings,'lab':lab,'sha':sha,'version':meta.get('artifact_version')}
            except Exception as exc:st.error(f'Experimento não concluído: {exc}')
    exp=st.session_state.get('experiment')
    if not exp or exp['settings']!=settings:st.info('Configure a máscara e execute o experimento para obter resultados.');return
    lab=exp['lab'];policy=st.radio('Política de revisão',['Maior cobertura','Mais revisão','Ajustar manualmente'],horizontal=True)
    threshold={'Maior cobertura':.2,'Mais revisão':.08}.get(policy,.08)
    if policy=='Ajustar manualmente':threshold=st.slider('Limiar do sinal para revisão',0.,.30,.08,.005)
    from geonexo.service import review_lab_result
    result=review_lab_result(lab,threshold);report=policy_metrics(lab,threshold)
    a,b,c=st.columns(3)
    a.metric('Ocultados',report['total']);b.metric('Estimativas mantidas',report['accepted']);c.metric('Em aberto',report['rejected'])
    st.caption(f"Fração real: {report['hidden_percent']:.2f}% da imagem · Cobertura: {report['coverage']:.2f}% da lacuna · {well.well_name}: {ROLES[cfg['well_id']]} do v1 · Modelo {exp['version']} / {exp['sha'][:12]}")
    if ROLES[cfg['well_id']]=='Treinamento':st.caption('Exemplo de treinamento: não é evidência independente de generalização.')
    limits,colors=contrast_controls(reference)
    overlay=st.toggle('Destacar regiões em aberto',True)
    reveal=st.toggle('Revelar a referência verdadeira',True)
    comparison=st.radio('Comparação científica',['CNN e política de revisão','OpenCV e CNN'],horizontal=True)
    revision=reset_control('validation-reset','Restaurar zoom dos quatro gráficos')+'-'+str(settings)
    fig=(method_comparison_figure(lab,depth,limits,revision,colors) if comparison=='OpenCV e CNN'
         else comparison_figure(lab,result,depth,limits,overlay,revision,reveal,colors))
    st.plotly_chart(fig,use_container_width=True,key='validation-'+revision,config=PLOT_CONFIG)
    st.caption('Original guardado somente para avaliação. A política usa a entrada mascarada, sem acesso aos valores ocultados. O indicador experimental não é probabilidade de erro.')
    display_metrics(lab,report,threshold,depth,str(settings))
    with st.expander('OpenCV · reconstrução de referência'):
        if st.checkbox('Exibir reconstrução OpenCV'):
            st.plotly_chart(image_figure(lab['baseline'],depth,'OpenCV · Telea',limits),use_container_width=True,config=PLOT_CONFIG)
    st.download_button('Exportar métricas do experimento · JSON',json.dumps({'well_id':cfg['well_id'],'source_file':source_file,'row_start':cfg['start'],'rows':cfg['count'],'mask':kind,'fraction':fraction,'seed':int(seed),'threshold':threshold,'sha':exp['sha'],'report':report,'limitations':LIMITATIONS},ensure_ascii=False,indent=2),file_name='geonexo-validacao.json',mime='application/json')


def governance():
    header('Configurações e governança','Versões, metodologia, fontes e limites de uso')
    repo,revision,_=model_config()
    a,b=st.columns(2)
    with a:
        st.subheader('Artefato de inferência')
        st.write(repo)
        value=st.text_input('Branch, tag ou commit do modelo',revision)
        if st.button('Aplicar revisão e verificar compatibilidade'):
            st.session_state['model_revision']=value
            cached_model.clear()
            get_model()
        active=st.session_state.get('active_metadata')
        if active:st.json(active)
        else:st.caption('Modelo ainda não carregado nesta sessão. A inspeção de imagens completas dispensa pesos.')
    with b:
        st.subheader('Proveniência e escopo')
        st.write('Petrobras · Wellbore Acoustic Image Database (WAID) · CC BY 4.0')
        st.code(audit_catalog()['revision'])
        st.caption('AMP em dB conforme README oficial WAID. DEPTH sem unidade confirmada no CSV; azimute por índice amostral. Nomes e profundidades foram mascarados pelo publicador.')
        st.markdown('[Fonte e licença WAID](https://github.com/petrobras/waid) · [Contrato do motor](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/docs/API_CONTRACT.md)')
    st.subheader('Metodologia e limitações')
    st.write(LIMITATIONS)
    st.caption('O detector de desvios compara a amostra com a média da vizinhança 11 × 11 normalizada pelo desvio padrão local. Continuidade circular apenas no azimute; profundidade com borda replicada. Regiões ausentes/retiradas são intervalos de linhas contíguas, não estruturas geológicas segmentadas.')
    st.subheader('Versões e compatibilidade')
    st.table([{'Versão':'geonexo-cnn-v1.0.0','Arquitetura':'SmallDenoiser + Dropout2d','Revisão publicada':'c18d1a24d483','Estado':'Experimental · avaliação documentada'}])
    st.write('Cada resultado guarda a revisão imutável que o produziu. Trocar branch/tag não converte arquitetura: uma arquitetura diferente exige carregador e pré-processamento compatíveis no motor. Comparações futuras devem repetir o mesmo poço, intervalo, máscara e semente. Não há segundo modelo compatível publicado para comparação numérica entre versões nesta versão.')
    st.markdown('[Evidências experimentais](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/VALIDATION.md) · [Diagnóstico do v1](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/README_JOAO_VICTOR.md)')
    st.caption('Código GeoNexo: licença ainda não definida; a licença do dataset não transfere direitos ao código. Sessão sem autenticação ou histórico persistente. Use apenas dados públicos autorizados. Serviços gratuitos, CPU integrada, orçamento R$ 0.')


with st.sidebar:
    st.markdown('<div class="sidebar-brand"><div class="brand-mark">G<span>·</span></div><div class="brand-word">GeoNexo<small>INSPEÇÃO & QUALIDADE</small></div></div>',unsafe_allow_html=True)
    st.markdown('<div class="nav-section">Ambiente de trabalho</div>',unsafe_allow_html=True)
    module=st.radio('Ambiente de trabalho',MODULES,key='module',label_visibility='collapsed')
    st.markdown('<div class="sidebar-status"><span class="runtime-chip">CPU</span><div>Execução integrada<small>Fontes públicas · modelo experimental<br>Decisão sob revisão especializada</small></div></div>',unsafe_allow_html=True)
try:
    {'Visão geral':overview,'Acervo de poços':catalog_page,'Estação de análise':station_page,
     'Central de revisão':review_page,'Relatórios':reports_page,'Validação de modelos':validation_page,
     'Configurações e governança':governance}[module]()
except Exception as exc:
    st.error('Não foi possível concluir esta operação. Os dados de origem não foram alterados.')
    with st.expander('Detalhes técnicos'):st.code(str(exc))
