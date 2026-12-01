from __future__ import annotations

import html
import json
import numpy as np
import streamlit as st
from geonexo.data import WELLS
from geonexo.inspection import audit_catalog
from geonexo.lab_metrics import policy_metrics
from geonexo_comparison import comparison_figure, paired_figure, image_figure
from analysis_record import create_snapshot,metadata_json,candidates_csv,matrix_csv,matrix_npz,store_snapshot
from runtime import cached_well,cached_raw,cached_lab,active_model,model_config,cached_model
from ui_common import theme,quality,contrast_controls,reset_control,PLOT_CONFIG,ROLES,MASKS,CATEGORIES,LIMITATIONS
from ui_validation import display_metrics

st.set_page_config(page_title='GeoNexo · Inspeção acústica',page_icon='◈',layout='wide')
theme()
MODULES=['Visão geral','Acervo de poços','Estação de análise','Central de revisão','Relatórios','Validação de modelos','Configurações e governança']
st.session_state.setdefault('records',{})
st.session_state.setdefault('notes',{})
st.session_state.setdefault('context',{'well_id':'tatu22','natural':False,'start':0,'count':64})


def navigate(module,well_id=None,natural=False):
    st.session_state['module']=module
    if well_id:
        st.session_state['context']={'well_id':well_id,'natural':natural,'start':0,'count':64}
        st.session_state.pop('well-control',None);st.session_state.pop('source-control',None)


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


def context_controls():
    current=st.session_state['context']
    with st.form('interval-controls'):
        a,b,c,d=st.columns([2.2,2.2,1,1])
        wid=a.selectbox('Poço',list(WELLS),index=list(WELLS).index(current['well_id']),format_func=lambda k:WELLS[k][0],key='well-control')
        source=b.selectbox('Fonte do intervalo',['AMP00 · amostra inicial','ANTILOPE-37 AMP09 · lacuna natural'],index=int(current['natural']),key='source-control')
        start=c.number_input('Primeira linha local',0,208,int(current['start']),step=8)
        count=d.selectbox('Linhas',[32,64],index=int(current['count']==64))
        submitted=st.form_submit_button('Abrir intervalo',type='primary')
    if submitted:
        natural=source.startswith('ANTILOPE')
        st.session_state['context']={'well_id':'antilope37' if natural else wid,'natural':natural,'start':min(start,64-count) if natural else min(start,240-count),'count':count}
    cfg=st.session_state['context']
    try:
        with st.spinner('Carregando o recorte selecionado…'):
            well=cached_well(cfg['well_id'],cfg['natural'])
    except Exception as exc:
        st.error('Não foi possível abrir o recorte. Verifique a conexão com a fonte WAID e tente novamente.')
        with st.expander('Detalhes técnicos'):st.code(str(exc))
        st.stop()
    with st.expander('Navegação por profundidade'):
        target=st.number_input('Posicionar intervalo em DEPTH',float(well.depth[0]),float(well.depth[-1]),float(well.depth[cfg['start']]),format='%.5f')
        if st.button('Localizar profundidade'):
            cfg['start']=min(int(np.searchsorted(well.depth,target)),len(well.depth)-cfg['count'])
            st.rerun()
    source_file='antilope37_AMP09.csv · últimas 64 linhas' if cfg['natural'] else cfg['well_id']+'_AMP00.csv · primeiras 240 linhas'
    original=well.values[cfg['start']:cfg['start']+cfg['count']]
    depth=well.depth[cfg['start']:cfg['start']+cfg['count']]
    st.markdown(f'<div class="context"><b>{well.well_name}</b> &nbsp; / &nbsp; {html.escape(source_file)}<br>DEPTH {depth[0]:.5f}–{depth[-1]:.5f} · {original.shape[0]} × {original.shape[1]} amostras · Petrobras WAID</div>',unsafe_allow_html=True)
    if cfg['natural']:st.caption('Lacuna terminal publicada na fonte; duas linhas ausentes, sem contexto abaixo. Índices locais referem-se ao recorte das últimas 64 linhas, não ao início de AMP09.')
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
    aid=st.selectbox('Inspeção da sessão',keys,index=keys.index(preferred) if preferred in keys else 0,
        format_func=lambda k:f"{records[k]['well_name']} · {records[k]['source_file']} · {k[:8]}")
    st.caption('Até seis inspeções na memória da sessão. A sessão não é um histórico persistente; exporte os resultados e as observações.')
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
    header('Estação de análise','Inspeção acústica, integridade e reconstrução assistida')
    cfg,well,original,depth,source_file=context_controls()
    missing=int(np.sum(~np.isfinite(original)))
    base=f"{cfg['well_id']}-{cfg['natural']}-{cfg['start']}-{cfg['count']}"
    limits,colors=contrast_controls(original)
    raw=reviewed=model_info=None
    threshold=.08
    if missing:
        st.info(f'{missing} amostras ausentes na fonte. A reconstrução será executada somente quando solicitada.')
        policy=st.radio('Política de revisão',['Mais revisão','Maior cobertura','Limiar manual'],horizontal=True)
        threshold={'Mais revisão':.08,'Maior cobertura':.20}.get(policy,.08)
        if policy=='Limiar manual':threshold=st.slider('Limiar do sinal experimental',0.,.30,.08,.005)
        if st.button('Executar reconstrução',type='primary'):st.session_state['run-'+base]=True
        if st.session_state.get('run-'+base):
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
    else:st.caption('Intervalo completo · medições preservadas · nenhuma inferência necessária.')
    snapshot=remember(create_snapshot(well,original,depth,cfg['start'],source_file,raw,reviewed,model_info,
        {'threshold':threshold if raw else None,'seed':7,'mc_samples':8 if raw else 0,'natural':cfg['natural']},limits,colors))
    quality(snapshot['integrity'])
    st.caption('Processamento: '+('reconstrução concluída / cache por revisão e intervalo' if raw else 'inspeção sem inferência')+' · Modelo: '+(model_info['version']+' / '+model_info['sha'][:12] if model_info else 'não executado'))
    mode=st.selectbox('Camada de inspeção',['Comparação lado a lado','Original','Reconstrução assistida','Divergência das previsões','Regiões em aberto','Desvios acústicos','Comparação detalhada · 4 painéis'])
    rev=reset_control('station-reset-'+base)
    revision=base+'-'+rev
    out=snapshot['reconstruction']
    if mode=='Comparação lado a lado':
        fig=paired_figure(original,out,depth,limits,revision,snapshot['abstained_mask'],colors)
        if not raw:
            fig.layout.annotations[1].text='Entrada · reconstrução não executada' if missing else 'Medições preservadas · sem inferência'
    elif mode=='Comparação detalhada · 4 painéis':
        if not raw:st.info('Execute a reconstrução de uma lacuna para comparar entrada, previsão e saída.');return
        lab={'reference':original,'masked':original,'model':snapshot['raw'],'artificial_mask':~np.isfinite(original)}
        fig=comparison_figure(lab,reviewed,depth,limits,True,revision,True,colors)
        st.caption('O painel Original contém a lacuna natural; não há referência verdadeira escondida.')
    else:
        values={'Original':original,'Reconstrução assistida':out,'Divergência das previsões':snapshot['signal'],
                'Regiões em aberto':np.where(snapshot['abstained_mask'],1.,np.nan),'Desvios acústicos':snapshot['anomaly_score']}[mode]
        if values is None:st.info('Execute a reconstrução para obter divergência das previsões.');return
        acoustic=mode in ['Original','Reconstrução assistida']
        unit='AMP · dB' if acoustic else ('Sinal experimental' if 'Divergência' in mode else 'Sinal relativo')
        fig=image_figure(values,depth,mode,limits if acoustic else None,unit,revision,
            abstained=snapshot['abstained_mask'] if mode=='Reconstrução assistida' else None)
        if acoustic:fig.data[0].colorscale=colors
    st.plotly_chart(fig,use_container_width=True,key='station-'+revision+'-'+mode,config=PLOT_CONFIG)
    st.caption('Escuro: sem valor · Âmbar: estimativa retirada · AMP em dB · DEPTH na unidade publicada · horizontal em índices. Cobertura não indica precisão.')
    a,b=st.columns(2)
    a.button('Revisar regiões deste intervalo',on_click=navigate,args=('Central de revisão',),use_container_width=True)
    b.button('Exportar análise',on_click=navigate,args=('Relatórios',),use_container_width=True)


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
    rid=st.selectbox('Localizar região',[i['region_id'] for i in items],format_func=lambda k:next(i['label']+' · '+CATEGORIES[i['category']] for i in items if i['region_id']==k))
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


def reports_page():
    header('Relatórios','Exportações da análise efetivamente realizada, com procedência e versão')
    snapshot=snapshot_selector()
    if snapshot is None:return
    aid=snapshot['analysis_id'];notes=st.session_state['notes'].get(aid,{})
    quality(snapshot['integrity'])
    st.write(f"{snapshot['well_name']} · {snapshot['source_file']} · análise {aid}")
    st.caption(f"Criada em {snapshot['created_utc']} (UTC). As observações exportadas refletem o estado atual desta sessão.")
    a,b=st.columns(2)
    a.download_button('Metadados e observações · JSON',metadata_json(snapshot,notes),f'geonexo-{aid}.json','application/json',use_container_width=True)
    b.download_button('Regiões candidatas · CSV',candidates_csv(snapshot,notes),f'geonexo-{aid}-revisao.csv','text/csv',use_container_width=True)
    if st.button('Preparar relatório PDF e matrizes',type='primary'):
        try:
            from reporting import report_pdf,image_png
            with st.spinner('Preparando os arquivos desta análise…'):
                st.session_state['exports']={'analysis_id':aid,'note_hash':json.dumps(notes,sort_keys=True),
                    'pdf':report_pdf(snapshot,notes),'csv':matrix_csv(snapshot),'npz':matrix_npz(snapshot),
                    'original_png':image_png(snapshot,'original'),'output_png':image_png(snapshot,'reconstruction',True)}
        except Exception as exc:st.error(f'Não foi possível gerar os arquivos. JSON e fila CSV continuam disponíveis: {exc}')
    bundle=st.session_state.get('exports')
    if bundle and bundle['analysis_id']==aid and bundle['note_hash']==json.dumps(notes,sort_keys=True):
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
    revision=reset_control('validation-reset','Restaurar zoom dos quatro gráficos')+'-'+str(settings)
    fig=comparison_figure(lab,result,depth,limits,overlay,revision,reveal,colors)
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
    st.markdown('<div class="brand">GeoNexo<small>INSPEÇÃO & QUALIDADE</small></div>',unsafe_allow_html=True)
    st.caption('Imagens acústicas de poços')
    module=st.radio('Ambiente de trabalho',MODULES,key='module')
    st.divider();st.caption('CPU integrada · fontes públicas\n\nModelo experimental · revisão humana')
try:
    {'Visão geral':overview,'Acervo de poços':catalog_page,'Estação de análise':station_page,
     'Central de revisão':review_page,'Relatórios':reports_page,'Validação de modelos':validation_page,
     'Configurações e governança':governance}[module]()
except Exception as exc:
    st.error('Não foi possível concluir esta operação. Os dados de origem não foram alterados.')
    with st.expander('Detalhes técnicos'):st.code(str(exc))
