"""Three-tab Streamlit workspace over the existing CPU scientific engine."""
from __future__ import annotations

import hashlib
import json
import re

import numpy as np
import streamlit as st

from geonexo.data import WELLS, parse_imported_csv
from geonexo.lab_metrics import policy_metrics
from geonexo.service import review_lab_result
from geonexo_comparison import image_figure, method_comparison_figure
from analysis_record import create_snapshot, metadata_json, candidates_csv, matrix_csv, matrix_npz
from copilot import answer as copilot_answer, local_answer, local_evidence
from reporting import report_pdf, image_png
from runtime import active_model, cached_lab, cached_raw, cached_well, model_config
from ui_common import PLOT_CONFIG, MASKS, category_label
from ui_validation import display_metrics

TABS=('Reconstrução','Incerteza','Produtividade')
MODES=('Lacuna simulada','Lacuna natural','Imagem original')


def style():
    st.markdown('''<style>
.stApp{background:#F5F7F6;color:#18352E;font-family:Inter,"Segoe UI",sans-serif}
.block-container{max-width:1370px;padding:1.4rem 1.7rem 3rem}
[data-testid="stSidebar"]{display:none}
.mvp-hero{background:#103B33;color:white;border-radius:15px;padding:22px 24px 12px;margin-top:10px;box-shadow:0 4px 12px #103b3310}
.mvp-brand{display:flex;gap:12px;align-items:center}.mvp-brand svg{width:44px;height:44px;color:#AEE0B5}
.mvp-brand strong{font-size:27px;letter-spacing:-1px;line-height:1}.mvp-brand small{display:block;font-size:10px;font-weight:650;letter-spacing:1.4px;color:#BEDBCE}
.st-key-mvp-header{background:#103B33;border-radius:15px;padding:0 24px 13px;margin-bottom:14px}
.st-key-mvp-header [role="radiogroup"]{display:flex;gap:8px;width:100%}
.st-key-mvp-header label[data-baseweb="radio"]{flex:1;justify-content:center;background:#1C4B40;border:1px solid #ffffff16;border-radius:8px;padding:11px!important;color:#D6E9DF}
.st-key-mvp-header label[data-baseweb="radio"]:has(input:checked){background:#E0F0E4;color:#176348}
.st-key-mvp-header label[data-baseweb="radio"]>div:first-child{display:none}
.st-key-mvp-header label[data-baseweb="radio"] p{font-size:15px;font-weight:700;color:#E6F2EB!important}
.st-key-mvp-header label[data-baseweb="radio"]:has(input:checked) p{color:#176348!important}
[data-testid="stMetric"]{background:white;border:1px solid #DCE5E0;border-radius:10px;padding:10px 14px}
[data-testid="stMetricValue"]{font-size:1.55rem!important;color:#176348}
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button{border-radius:8px}
[data-testid="stExpander"], [data-testid="stVerticalBlockBorderWrapper"]{border-color:#DCE5E0}
h1{font-size:1.65rem!important;letter-spacing:-.03em;margin-bottom:0!important}h2{font-size:1.2rem!important}
.mvp-note{background:white;border:1px solid #DCE5E0;border-radius:9px;padding:11px 14px;color:#536A60;font-size:13px;margin:10px 0}
.mvp-meta{color:#647A70;font-size:12px;margin:4px 0 12px}
@media(max-width:800px){.block-container{padding:1rem .65rem 2rem}.st-key-mvp-header{padding:0 9px 10px}.mvp-hero{padding:15px 10px 8px}.mvp-brand strong{font-size:23px}.mvp-brand small{font-size:8px}.st-key-mvp-header label[data-baseweb="radio"] p{font-size:11px!important}.st-key-mvp-toolbar [data-testid="stHorizontalBlock"]{flex-direction:row!important;flex-wrap:wrap!important;gap:8px!important}.st-key-mvp-toolbar [data-testid="stColumn"]{width:calc(50% - 4px)!important;min-width:0!important;flex:0 0 calc(50% - 4px)!important}}
</style>''',unsafe_allow_html=True)


def switch(tab):
    st.session_state['mvp_tab']=tab


def _imports():return st.session_state.setdefault('mvp_imports',{})


def _source_options(wid):
    if wid in WELLS:return ['AMP00']+(['AMP09'] if wid=='antilope37' else [])
    return list(_imports()[wid]['files'])


def _interval_counts(total):
    counts=[count for count in (32,64,240) if count<=total]
    if total<=240 and total not in counts:counts.append(total)
    return sorted(set(counts)) or [total]


def _well_label(wid):
    return WELLS[wid][0] if wid in WELLS else _imports().get(wid,{}).get('name',wid)+' · Importado'


def _remove_import(wid,source):
    imports=_imports()
    if wid not in imports:return
    imports[wid]['files'].pop(source,None)
    if not imports[wid]['files']:imports.pop(wid)
    affected=[key for key,owner in st.session_state.get('mvp_context_sources',{}).items() if owner==(wid,source)]
    for key in affected:
        st.session_state.get('mvp_results',{}).pop(key,None)
        st.session_state.get('mvp_notes',{}).pop(key,None)
        st.session_state['mvp_context_sources'].pop(key,None)
        for analysis_id in st.session_state.get('mvp_context_analysis',{}).pop(key,set()):
            st.session_state.pop('mvp-chat-'+analysis_id,None)
            st.session_state.pop('mvp_report_selection_'+analysis_id,None)
            if st.session_state.get('mvp_exports',{}).get('analysis_id')==analysis_id:
                st.session_state.pop('mvp_exports',None)
    st.session_state['mvp_pending_well']=wid if wid in imports else next(iter(imports),'tatu22')
    st.session_state.pop('mvp_source',None)


def import_panel():
    st.caption('Somente CSV autorizado e não confidencial. Arquivos próprios ficam nesta sessão e não são enviados ao Gemini.')
    with st.form('mvp-import-form',clear_on_submit=False):
        name=st.text_input('Identificador do poço',max_chars=60,placeholder='Ex.: SEAP-01')
        uploaded=st.file_uploader('Arquivo acústico · CSV UTF-8',type=['csv'])
        sentinel=st.text_input('Código de ausência',value='-9999',help='Células vazias também representam ausência.')
        unit=st.selectbox('Unidade AMP declarada',['Não informada','dB'])
        submitted=st.form_submit_button('Validar e adicionar',type='primary')
    template='DEPTH;'+';'.join(f'IMG_AMP[{i}]' for i in range(180))+'\n'
    st.download_button('Baixar cabeçalho modelo · CSV',template.encode(),'geonexo-modelo.csv','text/csv')
    st.caption('DEPTH crescente; 180 colunas IMG_AMP[0]–[179]; 8–5.000 linhas; até 12 MiB. Ponto e vírgula e decimal com vírgula ou ponto.')
    if submitted:
        try:
            if uploaded is None:raise ValueError('Selecione um CSV.')
            clean=re.sub(r'[^a-z0-9]+','-',name.casefold()).strip('-')
            if not clean:raise ValueError('Informe o identificador do poço.')
            wid='import-'+clean
            code=float(sentinel.strip().replace(',','.'))
            data=uploaded.getvalue();sha=hashlib.sha256(data).hexdigest()
            existing=_imports()
            if sum(len(item['files']) for item in existing.values())>=6:
                raise ValueError('Limite de seis arquivos por sessão. Remova um arquivo antes de adicionar outro.')
            if sum(len(file['well'].values) for item in existing.values() for file in item['files'].values())>20000:
                raise ValueError('Limite de amostras da sessão atingido. Remova um arquivo antes de adicionar outro.')
            well=parse_imported_csv(data,wid,name.strip(),(code,),unit if unit=='dB' else 'não informada')
            imports=_imports();record=imports.setdefault(wid,{'name':name.strip(),'files':{}})
            if record['name']!=name.strip():raise ValueError('Este identificador já pertence a outro poço da sessão.')
            if sha in record['files']:raise ValueError('Este arquivo já está no catálogo da sessão.')
            record['files'][sha]={'name':uploaded.name,'well':well,'sha':sha}
            st.session_state['mvp_pending_well']=wid
            st.session_state['mvp_pending_source']=sha
            st.session_state['mvp_pending_mode']='Lacuna natural' if not np.isfinite(well.values).all() else 'Imagem original'
            st.rerun()
        except ValueError as exc:st.error(str(exc))


def toolbar():
    removal=st.session_state.pop('mvp_pending_remove',None)
    if removal:_remove_import(*removal)
    pending=st.session_state.pop('mvp_pending_well',None)
    if pending:
        st.session_state['mvp_well']=pending
        st.session_state.pop('mvp_source',None)
    pending_mode=st.session_state.pop('mvp_pending_mode',None)
    if pending_mode:st.session_state['mvp_mode']=pending_mode
    with st.container(border=True,key='mvp-toolbar'):
        a,b,c,d,e,f=st.columns([1.35,1,1,.8,.85,.75],vertical_alignment='bottom')
        options=[*WELLS,*_imports()]
        labels={item:_well_label(item) for item in options}
        with a:wid=st.selectbox('Poço selecionado',options,format_func=lambda item:labels.get(item,item),key='mvp_well')
        source_options=_source_options(wid)
        if st.session_state.get('mvp_source') not in source_options:st.session_state.pop('mvp_source',None)
        pending_source=st.session_state.pop('mvp_pending_source',None)
        if pending_source in source_options:st.session_state['mvp_source']=pending_source
        source_labels={item:item if wid in WELLS else _imports()[wid]['files'][item]['name'] for item in source_options}
        with b:source=st.selectbox('Arquivo acústico',source_options,format_func=lambda item:source_labels.get(item,item),key='mvp_source')
        with c:mode=st.selectbox('Tipo de análise',MODES,key='mvp_mode')
        with d:contrast=st.selectbox('Contraste',['P2–P98','Escala completa'],key='mvp_contrast')
        with e:
            with st.popover('Importar poço',use_container_width=True):import_panel()
        with f:st.button('Relatório',on_click=lambda:st.session_state.update(mvp_report_open=True),use_container_width=True)
    if wid in WELLS:
        natural=source=='AMP09'
        well=cached_well(wid,natural)
        file='antilope37_AMP09.csv · últimas 64 linhas' if natural else wid+'_AMP00.csv · primeiras 240 linhas'
    else:
        record=_imports()[wid]['files'][source]
        well=record['well'];file=record['name']
    total=len(well.depth)
    with st.expander('Parâmetros avançados · intervalo, máscara e modelo'):
        a,b,c,d=st.columns(4)
        with a:
            counts=_interval_counts(total)
            if st.session_state.get('mvp_count') not in [None,*counts]:st.session_state.pop('mvp_count',None)
            count=st.selectbox('Quantidade de linhas',counts,index=counts.index(64) if 64 in counts else len(counts)-1,key='mvp_count')
        starts={'Início':0,'Centro':max(0,(total-count)//2),'Final':total-count}
        with b:interval=st.selectbox('Intervalo analisado',list(starts)+['Personalizado'],key='mvp_interval')
        with c:
            if interval=='Personalizado':
                custom_start=min(max(int(st.session_state.get('mvp_start',starts['Início'])),0),total-count)
                if st.session_state.get('mvp_start')!=custom_start:st.session_state['mvp_start']=custom_start
                start=st.number_input('Primeira linha local',0,total-count,custom_start,key='mvp_start')
            else:start=starts[interval]
        with d:kind=st.selectbox('Formato da máscara',list(MASKS),format_func=MASKS.get,key='mvp_mask')
        a,b,c=st.columns(3)
        with a:fraction=st.slider('Fração solicitada (%)',5,40,18,key='mvp_fraction')/100
        with b:seed=st.number_input('Semente',0,10000,7,key='mvp_seed')
        with c:st.caption('Modelo '+model_config()[3]+' em CPU · revisão '+model_config()[1])
        if wid not in WELLS and st.button('Remover arquivo importado'):
            st.session_state['mvp_pending_remove']=(wid,source)
            st.rerun()
    values=well.values[start:start+count];depth=well.depth[start:start+count]
    finite=values[np.isfinite(values)]
    if not finite.size:
        st.error('O intervalo selecionado não possui medições para orientar a reconstrução. Escolha um intervalo com contexto medido.')
        st.stop()
    limits=(tuple(np.percentile(finite,[2,98])) if contrast=='P2–P98' else (float(finite.min()),float(finite.max())))
    signature={'well':wid,'source':source,'source_hash':source if wid not in WELLS else None,
               'start':start,'count':count,'mode':mode,'mask':kind,'fraction':fraction,'seed':int(seed),'model':model_config()[1],
               'model_file':model_config()[3]}
    key=hashlib.sha256(json.dumps(signature,sort_keys=True).encode()).hexdigest()[:16]
    st.session_state.setdefault('mvp_context_sources',{})[key]=(wid,source)
    source_label='WAID · CC BY 4.0' if wid in WELLS else 'Arquivo importado nesta sessão'
    st.caption(f'{well.well_name} / {file} · DEPTH {depth[0]:.5f}–{depth[-1]:.5f} · {len(depth)} × 180 · {source_label}')
    return {'well':well,'wid':wid,'file':file,'source':source,'mode':mode,'start':start,'count':count,
            'kind':kind,'fraction':fraction,'seed':int(seed),'values':values,'depth':depth,'limits':limits,'key':key}


def _run_analysis(ctx):
    if ctx['mode']=='Imagem original':return None
    if ctx['mode']=='Lacuna natural' and np.isfinite(ctx['values']).all():return None
    try:
        with st.spinner('Carregando pesos públicos e executando inferência em CPU…'):
            model,meta,sha,lock=active_model()
            well=ctx['well'];start=ctx['start'];count=ctx['count']
            if ctx['mode']=='Lacuna simulada':
                if ctx['wid'] in WELLS:lab=cached_lab(sha,model_config()[3],ctx['wid']+str(ctx['source']=='AMP09'),start,count,ctx['kind'],ctx['fraction'],ctx['seed'],well,model,lock)
                else:
                    from geonexo.service import evaluate_interval
                    with lock:lab=evaluate_interval(well,model,ctx['depth'],ctx['values'],start,ctx['kind'],ctx['fraction'],ctx['seed'])
                result={'lab':lab,'raw':{'reconstruction':lab['model'],'uncertainty_score':lab['uncertainty_score'],
                    'risk_db':lab.get('risk_db'),'high_risk_threshold':lab.get('high_risk_threshold')},'input':lab['masked']}
            else:
                if ctx['wid'] in WELLS:raw=cached_raw(sha,model_config()[3],ctx['wid'],ctx['source']=='AMP09',start,count,well,model,lock)
                else:
                    from geonexo.service import analyze_interval
                    with lock:raw=analyze_interval(well,model,ctx['depth'],ctx['values'],start,1e9,ctx['seed'])
                raw=dict(raw)
                if meta.get('model_id')=='geonexo-unet-v2':
                    raw['high_risk_threshold']=meta['policy']['high_risk_threshold']
                result={'lab':None,'raw':raw,'input':raw['original']}
            result['model']={'version':meta.get('artifact_version','CNN v1'),'model_id':meta.get('model_id','geonexo-cnn-v1'),
                             'sha':sha,'repo':model_config()[0],'weights_filename':model_config()[3],
                             'recommended_thresholds':meta.get('policy',{}).get('presets',{}),
                             'limitations':meta.get('limitations')}
            if meta.get('model_id')=='geonexo-unet-v2':
                st.session_state['mvp_threshold']=meta['policy']['presets']['equilibrio']
            st.session_state.setdefault('mvp_results',{})[ctx['key']]=result
            while len(st.session_state['mvp_results'])>4:st.session_state['mvp_results'].pop(next(iter(st.session_state['mvp_results'])))
            return result
    except Exception as exc:
        st.error('Inferência indisponível. Os valores medidos continuam preservados.')
        with st.expander('Detalhes técnicos'):st.code(str(exc))
        return None


def _current(ctx):
    saved=st.session_state.setdefault('mvp_results',{}).get(ctx['key'])
    threshold=st.session_state.get('mvp_threshold',.2)
    if saved:
        raw=saved['raw']
        if saved['lab']:reviewed=review_lab_result(saved['lab'],threshold)
        else:reviewed=review_lab_result({'masked':raw['original'],'model':raw['reconstruction'],
              'uncertainty_score':raw['uncertainty_score'],
              **({'high_risk_threshold':raw['high_risk_threshold']} if raw.get('high_risk_threshold') is not None else {})},threshold)
        original=saved['input'];model=saved['model']
    else:raw=reviewed=model=None;original=ctx['values']
    params={'mode':ctx['mode'],'mask':ctx['kind'] if ctx['mode']=='Lacuna simulada' else None,
            'fraction':ctx['fraction'] if ctx['mode']=='Lacuna simulada' else None,
            'seed':ctx['seed'],'threshold':threshold if saved else None}
    snapshot=create_snapshot(ctx['well'],original,ctx['depth'],ctx['start'],ctx['file'],raw,reviewed,model,params,ctx['limits'])
    if saved and saved['lab']:
        snapshot['experimental_metrics']=saved['lab']['metrics']
        snapshot['interpolation_metrics']=saved['lab']['metrics'].get('interpolation')
        snapshot['reference']=np.asarray(saved['lab']['reference'],float).copy()
        for candidate in snapshot['candidates']:
            if candidate['category']=='missing':
                candidate['message']='Valor ocultado artificialmente para validação; o original verdadeiro foi guardado.'
    st.session_state.setdefault('mvp_context_analysis',{}).setdefault(ctx['key'],set()).add(snapshot['analysis_id'])
    return snapshot,saved,reviewed


def _figure(matrix,ctx,title,unit=None,alerts=None,focus=None,abstained=None):
    fig=image_figure(matrix,ctx['depth'],title,ctx['limits'] if unit is None else None,
                     unit or ('AMP · dB' if ctx['well'].value_unit=='dB' else 'AMP · unidade não informada'),
                     revision=ctx['key']+'-'+str(st.session_state.get('mvp_zoom_rev',0)),focus=focus,abstained=abstained,alerts=alerts)
    st.plotly_chart(fig,use_container_width=True,config=PLOT_CONFIG)


def reconstruction(ctx,snapshot,saved):
    st.title('Reconstrução acústica')
    st.caption('Identifique dados ausentes e compare estimativas de recuperação.')
    if ctx['mode']=='Lacuna simulada':
        if not saved:
            st.info('Experimento controlado: uma máscara artificial ocultará valores conhecidos. Execute a análise para comparar métodos reais.')
            if st.button('Executar análise',type='primary'): _run_analysis(ctx);st.rerun()
            _figure(ctx['values'],ctx,'Original verdadeiro')
            return
        lab=saved['lab'];hidden=int(np.asarray(lab['artificial_mask'],bool).sum());total=ctx['values'].size
        a,b,c=st.columns(3);a.metric('Amostras totais',f'{total:,}');b.metric('Ocultadas artificialmente',f'{hidden:,}');c.metric('Medidas na entrada',f'{total-hidden:,}')
        st.button('Restaurar os quatro gráficos',on_click=lambda:st.session_state.update(mvp_zoom_rev=st.session_state.get('mvp_zoom_rev',0)+1))
        unit='AMP · dB' if ctx['well'].value_unit=='dB' else 'AMP · unidade não informada'
        fig=method_comparison_figure(lab,ctx['depth'],ctx['limits'],ctx['key']+'-'+str(st.session_state.get('mvp_zoom_rev',0)),unit=unit)
        st.plotly_chart(fig,use_container_width=True,config=PLOT_CONFIG)
        a,b=st.columns(2)
        model_name='U-Net v2' if saved and saved['model'].get('model_id')=='geonexo-unet-v2' else 'CNN v1'
        for col,name,key in [(a,'OpenCV','baseline'),(b,model_name,'model')]:
            scores=lab['metrics'][key]
            suffix=' dB' if ctx['well'].value_unit=='dB' else ' · unidade não informada'
            col.metric(name+' · MAE / RMSE',f"{scores['mae']:.4f} / {scores['rmse']:.4f}{suffix}" if scores else 'Não aplicável')
        st.caption('Mesma referência e máscara para ambos os métodos. O menor erro neste recorte não demonstra superioridade geral.')
    elif ctx['mode']=='Lacuna natural' and np.isfinite(ctx['values']).all():
        st.info('Este intervalo não contém lacunas naturais conhecidas. Selecione ANTILOPE-37 AMP09 Final ou um CSV com ausência declarada.')
        _figure(ctx['values'],ctx,'Imagem completa')
    elif ctx['mode']=='Lacuna natural':
        missing=snapshot['integrity']['missing'];a,b,c=st.columns(3)
        a.metric('Amostras',f"{snapshot['integrity']['total']:,}");b.metric('Ausentes na fonte',f'{missing:,}');c.metric('Medidas',f"{snapshot['integrity']['measured']:,}")
        if not saved:
            st.info(f"{missing:,} {'posição' if missing==1 else 'posições'} sem medição. Reconstrução ainda não executada; nenhuma métrica de erro sem referência verdadeira.")
            if st.button('Executar reconstrução',type='primary'):_run_analysis(ctx);st.rerun()
            _figure(ctx['values'],ctx,'Imagem medida · lacunas naturais')
        else:
            a,b=st.columns(2)
            with a:_figure(ctx['values'],ctx,'Imagem medida · lacuna natural')
            with b:_figure(snapshot['reconstruction'],ctx,'Resultado após revisão',abstained=snapshot['abstained_mask'])
            st.caption('Medições preservadas; estimativas e posições em aberto identificadas. MAE/RMSE indisponíveis sem referência verdadeira.')
    else:
        a,b,c=st.columns(3);a.metric('Amostras',f"{snapshot['integrity']['total']:,}");b.metric('Medições',f"{snapshot['integrity']['measured']:,}");c.metric('Ausentes','0')
        _figure(ctx['values'],ctx,'Imagem acústica original')
        st.info('Intervalo completo. Nenhuma reconstrução necessária.')
    st.button('Avaliar incerteza',on_click=switch,args=('Incerteza',),type='primary')


def uncertainty(ctx,snapshot,saved,reviewed):
    st.title('Incerteza das estimativas')
    if not saved:
        st.info('Execute primeiro a reconstrução ou experimento na primeira aba.' if ctx['mode']!='Imagem original' else 'Imagem completa: a política de abstenção não se aplica.')
        return
    presets=(saved['model'].get('recommended_thresholds') or {}) if saved else {}
    choices=['Maior cobertura','Equilíbrio','Mais revisão','Limiar manual'] if presets else ['Maior cobertura','Mais revisão','Limiar manual']
    policy=st.radio('Política de revisão',choices,horizontal=True,key='mvp_policy')
    with st.expander('Limiar experimental'):
        manual=st.slider('Limiar do sinal para revisão',0.,.30,.08,.005,key='mvp_manual')
    threshold=({'Maior cobertura':presets['maior_cobertura'],'Equilíbrio':presets['equilibrio'],
                'Mais revisão':presets['mais_revisao']} if presets else {'Maior cobertura':.20,'Mais revisão':.08}).get(policy,manual)
    if threshold!=st.session_state.get('mvp_threshold',.2):
        st.session_state['mvp_threshold']=threshold;st.rerun()
    stats=snapshot['integrity'];a,b,c=st.columns(3)
    a.metric('Estimativas mantidas',f"{stats['accepted']:,}");b.metric('Em aberto',f"{stats['open']:,}");c.metric('Cobertura',f"{stats['coverage_gap_percent']:.1f}%" if stats['coverage_gap_percent'] is not None else 'N/A')
    st.progress(stats['coverage_gap_percent']/100 if stats['coverage_gap_percent'] is not None else 0)
    st.caption('Verde: mantidas · âmbar: em aberto. Cobertura não é precisão. '+
               ('O sinal v2 é risk_db / 10; risk_db estima erro absoluto em dB e não é probabilidade.' if presets else
                'O sinal v1 é divergência experimental não calibrada.'))
    a,b=st.columns(2)
    with a:_figure(snapshot['raw'],ctx,'Previsão bruta')
    with b:_figure(snapshot['reconstruction'],ctx,'Saída após revisão',abstained=snapshot['abstained_mask'])
    signal=np.where(~np.isfinite(snapshot['original']),snapshot['signal'],np.nan)
    a,b=st.columns(2)
    with a:_figure(signal,ctx,'Risco estimado / 10' if presets else 'Divergência entre previsões','Sinal relativo')
    with b:
        if saved['lab']:
            from geonexo.lab_metrics import error_maps
            error=error_maps(saved['lab'])['model']
            _figure(error,ctx,'Erro observado · '+('U-Net v2' if presets else 'CNN v1'),'Erro · dB' if ctx['well'].value_unit=='dB' else 'Erro · unidade não informada')
        else:
            _figure(np.where(~np.isfinite(ctx['values']),1.,np.nan),ctx,'Localização da lacuna','Máscara · 1 = ausência')
    if saved['lab']:
        report=policy_metrics(saved['lab'],threshold)
        scores=report['after']['model']
        suffix=' dB' if ctx['well'].value_unit=='dB' else ' · unidade não informada'
        st.caption('Erro nos pixels mantidos: '+(f"MAE {scores['mae']:.4f}{suffix} · RMSE {scores['rmse']:.4f}{suffix}" if scores else 'MAE/RMSE não aplicáveis em cobertura zero.'))
        display_metrics(saved['lab'],report,threshold,ctx['depth'],ctx['key'],unit=ctx['well'].value_unit)
    else:st.caption('Lacuna natural: não existe referência verdadeira para MAE/RMSE.')
    st.button('Abrir revisão inteligente',on_click=switch,args=('Produtividade',),type='primary')


def productivity(ctx,snapshot,saved):
    st.title('Revisão inteligente')
    st.caption('Transforme indicadores reais em ações de inspeção; a decisão final é do especialista.')
    candidates=snapshot['candidates'];notes=st.session_state.setdefault('mvp_notes',{}).setdefault(ctx['key'],{})
    reviewed=sum(notes.get(c['region_id'],{}).get('status')=='Revisado' for c in candidates)
    a,b,c=st.columns(3);a.metric('Regiões sinalizadas',len(candidates));b.metric('Revisadas na sessão',reviewed);c.metric('Pendentes',len(candidates)-reviewed)
    evidence=local_evidence(snapshot)
    with st.container(border=True):
        a,b=st.columns([1.3,1])
        with a:
            st.subheader('GeoNexo Copilot')
            st.write(local_answer(evidence)['answer'])
            st.caption('Síntese automática local · indicadores da inspeção atual.')
        with b:
            st.subheader('Próxima ação recomendada')
            st.write(('Revise '+candidates[0]['label']+' primeiro e registre a avaliação.' if candidates else 'Nenhuma região candidata pelo critério atual.'))
            st.caption('Ordem operacional, sem classificação de risco geológico.')
    if candidates:
        ids=[c['region_id'] for c in candidates]
        pending=st.session_state.pop('mvp_pending_region',None)
        if pending in ids:st.session_state['mvp_region-'+ctx['key']]=pending
        selected=st.selectbox('Fila de revisão',ids,key='mvp_region-'+ctx['key'],format_func=lambda rid:next(f"{c['label']} · {category_label(snapshot,c['category'])} · DEPTH {c['depth_from']:.5f}" for c in candidates if c['region_id']==rid))
        region=next(c for c in candidates if c['region_id']==selected)
        focus=region if st.session_state.get('mvp_focus')==selected else None
        if st.button('Localizar região na imagem'):st.session_state['mvp_focus']=selected;st.rerun()
        if focus and st.button('Restaurar imagens relacionadas'):st.session_state.pop('mvp_focus');st.rerun()
    else:region=focus=None
    a,b=st.columns(2)
    with a:_figure(snapshot['original'],ctx,'Imagem acústica · regiões sinalizadas',alerts=candidates,focus=focus)
    with b:_figure(snapshot['anomaly_score'],ctx,'Mapa de desvios locais','Sinal relativo',alerts=candidates,focus=focus)
    left,right=st.columns([1,1.1])
    with left:
        st.subheader('Fila de revisão')
        if region:
            st.write(f"**{region['label']} · {category_label(snapshot,region['category'])}** — {region['message']}")
            prior=notes.get(region['region_id'],{})
            with st.form('mvp-note-'+ctx['key']+'-'+region['region_id']):
                status=st.checkbox('Marcar como revisada',prior.get('status')=='Revisado')
                observation=st.text_area('Observação do especialista',prior.get('observation',''),max_chars=4000)
                decision=st.text_area('Decisão manual',prior.get('decision',''),max_chars=2000)
                if st.form_submit_button('Salvar revisão'):
                    notes[region['region_id']]={'status':'Revisado' if status else 'Pendente','observation':observation,'decision':decision}
                    st.rerun()
        else:st.info('Nenhum alerta para revisar neste intervalo.')
        st.download_button('Exportar fila · CSV',candidates_csv(snapshot,notes),'geonexo-revisao.csv','text/csv')
    with right:
        st.subheader('Converse com a GeoNexo')
        st.caption(f"Contexto: {ctx['well'].well_name} / {ctx['file']}")
        quick=st.columns(2)
        questions=['Resumir o poço','O que revisar primeiro?','Qual método foi melhor?','Posso confiar na IA?']
        asked=next((question for col,question in zip([*quick,*quick],questions) if col.button(question,key='mvp-quick-'+ctx['key']+'-'+question)),None)
        if region and st.button('Por que esta região foi sinalizada?'):asked='Por que esta região foi sinalizada?'
        prompt=st.text_input('Pergunte sobre o intervalo',key='mvp-question-'+ctx['key'])
        if st.button('Enviar pergunta') and prompt.strip():asked=prompt.strip()
        chat_key='mvp-chat-'+snapshot['analysis_id']
        if asked:
            response=copilot_answer(snapshot,asked,region['region_id'] if region else None)
            st.session_state.setdefault(chat_key,[]).append({'question':asked,'response':response})
            st.session_state[chat_key]=st.session_state[chat_key][-6:]
        for index,turn in enumerate(st.session_state.get(chat_key,[])):
            st.markdown('**Pergunta:** '+turn['question'])
            st.write(turn['response']['answer']);st.caption('Origem: '+turn['response']['origin'])
            if turn['response'].get('fallback_reason'):st.caption('Motivo do fallback: '+turn['response']['fallback_reason'])
            target=turn['response'].get('focus_region')
            if target in [c['region_id'] for c in candidates] and st.button('Localizar região indicada',key=f'mvp-chat-focus-{index}'):
                st.session_state['mvp_focus']=target;st.session_state['mvp_pending_region']=target;st.rerun()
        if st.session_state.get(chat_key):
            latest=st.session_state[chat_key][-1]['response']
            if st.button('Usar resposta no relatório',key='mvp-use-report-'+ctx['key']):
                st.session_state['mvp_report_selection_'+snapshot['analysis_id']]={'text':latest['answer'],'origin':latest['origin']}
                st.success('Parecer selecionado para esta inspeção.')
        st.button('Preparar relatório de inspeção',on_click=lambda:st.session_state.update(mvp_report_open=True),type='primary')


def report_dialog(snapshot,ctx):
    notes=st.session_state.setdefault('mvp_notes',{}).get(ctx['key'],{})
    selected=st.session_state.get('mvp_report_selection_'+snapshot['analysis_id'])
    st.subheader('Relatório de inspeção')
    if st.button('Fechar relatório'):
        st.session_state['mvp_report_open']=False
        st.rerun()
    st.write(f"{snapshot['well_name']} · {snapshot['source_file']} · DEPTH {snapshot['depth'][0]:.5f}–{snapshot['depth'][-1]:.5f}")
    include=st.checkbox('Incluir síntese do Copilot',value=bool(selected))
    opinion=None
    if include and selected:
        text=st.text_area('Parecer para revisão humana',selected['text'],max_chars=1800)
        opinion={'text':text,'origin':selected['origin']+' · revisado pelo especialista'} if text.strip() else None
    st.caption('O relatório é uma inspeção assistida; não constitui laudo geológico certificado.')
    if st.button('Preparar PDF e matrizes',type='primary'):
        st.session_state['mvp_exports']={'analysis_id':snapshot['analysis_id'],'notes':json.dumps(notes,sort_keys=True),
             'opinion':json.dumps(opinion,sort_keys=True),'pdf':report_pdf(snapshot,notes,opinion),
             'csv':matrix_csv(snapshot),'npz':matrix_npz(snapshot),'original':image_png(snapshot,'original'),
             'result':image_png(snapshot,'reconstruction',True)}
    bundle=st.session_state.get('mvp_exports')
    if bundle and bundle['analysis_id']==snapshot['analysis_id'] and bundle['notes']==json.dumps(notes,sort_keys=True) and bundle['opinion']==json.dumps(opinion,sort_keys=True):
        st.download_button('Baixar relatório · PDF',bundle['pdf'],f"geonexo-{snapshot['analysis_id']}.pdf",'application/pdf')
        st.download_button('Matrizes · CSV',bundle['csv'],f"geonexo-{snapshot['analysis_id']}.csv",'text/csv')
        st.download_button('Matrizes e máscaras · NPZ',bundle['npz'],f"geonexo-{snapshot['analysis_id']}.npz",'application/octet-stream')
        st.download_button('Imagem original · PNG',bundle['original'],f"geonexo-{snapshot['analysis_id']}-original.png",'image/png')
        st.download_button('Resultado · PNG',bundle['result'],f"geonexo-{snapshot['analysis_id']}-resultado.png",'image/png')
    st.download_button('Metadados e observações · JSON',metadata_json(snapshot,notes),f"geonexo-{snapshot['analysis_id']}.json",'application/json')
    st.download_button('Regiões candidatas · CSV',candidates_csv(snapshot,notes),f"geonexo-{snapshot['analysis_id']}-regioes.csv",'text/csv')


def run():
    style()
    st.session_state.setdefault('mvp_tab','Reconstrução')
    st.session_state.setdefault('mvp_mode','Lacuna simulada')
    with st.container(key='mvp-header'):
        st.markdown('''<div class="mvp-hero"><div class="mvp-brand"><svg viewBox="0 0 44 44" fill="none" stroke="currentColor" stroke-width="3.3" stroke-linecap="round" aria-hidden="true"><path d="M4 10Q22 0 40 10 M4 18Q22 8 40 18 M4 26Q22 16 40 26 M4 34Q22 24 40 34"/></svg><div><strong>GeoNexo</strong><small>INTELIGÊNCIA ACÚSTICA DE POÇOS</small></div></div></div>''',unsafe_allow_html=True)
        tab=st.radio('Navegação',TABS,horizontal=True,key='mvp_tab',label_visibility='collapsed')
    try:
        ctx=toolbar()
        if st.session_state.get('mvp_focus_context')!=ctx['key']:
            st.session_state.pop('mvp_focus',None)
            st.session_state['mvp_focus_context']=ctx['key']
        snapshot,saved,reviewed=_current(ctx)
        if tab=='Reconstrução':reconstruction(ctx,snapshot,saved)
        elif tab=='Incerteza':uncertainty(ctx,snapshot,saved,reviewed)
        else:productivity(ctx,snapshot,saved)
        if st.session_state.get('mvp_report_open'):
            with st.container(border=True):report_dialog(snapshot,ctx)
        with st.expander('Fontes, versão e limites de uso'):
            st.write(snapshot['limitations'])
            st.caption('Fonte WAID CC BY 4.0; arquivos importados permanecem somente na sessão. Modelo '+model_config()[0]+' · revisão '+model_config()[1]+'. Orçamento R$ 0.')
    except Exception as exc:
        st.error('Não foi possível concluir esta operação. Os dados de origem não foram alterados.')
        with st.expander('Detalhes técnicos'):st.code(str(exc))
