"""Real-data smoke test, including Streamlit reruns. Run manually with network access."""
import json
import os
import time
from pathlib import Path
import numpy as np
from streamlit.testing.v1 import AppTest
from geonexo.data import WELLS
from geonexo.model import load_model
from geonexo.model_hub import download_model_bundle
from geonexo.service import evaluate_interval, review_lab_result
from geonexo.lab_metrics import policy_metrics
from geonexo_frontend import load_demo_catalog

os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN'] = '1'
started=time.perf_counter()
bundle=download_model_bundle('LuisFelipeRC/geonexo-models',token=False,cache_dir='.cache/huggingface')
model=load_model(bundle.weights_path,architecture=bundle.metadata['architecture'])
import torch
torch.set_num_threads(1)
results=[]
for well_id in WELLS:
    well=load_demo_catalog('.cache/waid',well_id)[well_id]
    assert np.isfinite(well.values).all()
    for kind in ['blocks','stripes','scattered']:
        lab=evaluate_interval(well,model,well.depth[:64],well.values[:64],0,kind,.18,7)
        reports=[]
        for threshold in [0.,.08,.2]:
            report=policy_metrics(lab,threshold)
            reviewed=np.asarray(review_lab_result(lab,threshold)['reconstruction'],float)
            masked=np.asarray(lab['masked'],float)
            measured=np.isfinite(masked)
            np.testing.assert_array_equal(reviewed[measured],masked[measured])
            reports.append(report)
        results.append({'well':well_id,'mask':kind,'policies':reports})
        print(well_id,kind,'accepted:',[r['accepted'] for r in reports],flush=True)

import geonexo.service as service
original_analyze=service.analyze_interval
calls=[]
def counted(*args,**kwargs):
    calls.append(1)
    return original_analyze(*args,**kwargs)
service.analyze_interval=counted
app=AppTest.from_file('app.py',default_timeout=120).run()
def clean():
    assert not app.exception and not app.error, (app.exception,app.error)
def module(name):
    app.radio(key='module').set_value(name).run();clean()
def button(label):
    next(b for b in app.button if b.label==label).click().run();clean()
def select(label,value):
    next(s for s in app.selectbox if s.label==label).set_value(value).run();clean()
clean()
assert app.radio(key='module').value=='Visão geral'
assert not calls
module('Acervo de poços')
next(t for t in app.text_input if t.label=='Pesquisar poço').set_value('ANTILOPE').run();clean()
assert len(app.dataframe[0].value)==2
button('Iniciar inspeção deste poço')
assert app.radio(key='module').value=='Estação de análise'
assert not calls
assert not app.session_state['records'][app.session_state['selected_analysis']]['model']
assert len(app.get('plotly_chart'))==1
assert not any(b.label=='Executar reconstrução' for b in app.button)
# Session inspection and export without inference.
module('Relatórios');button('Preparar relatório PDF e matrizes')
assert app.session_state['exports']['pdf'].startswith(b'%PDF')
# Open genuine missing data and execute only once.
module('Visão geral');button('Inspecionar lacuna natural')
assert not calls
button('Executar reconstrução')
assert len(calls)==1
snapshot=app.session_state['records'][app.session_state['selected_analysis']]
assert snapshot['integrity']['missing']==360
assert snapshot['integrity']['accepted']==261
select('Contraste','P2–P98')
next(r for r in app.radio if r.label=='Política de revisão').set_value('Maior cobertura').run();clean()
assert len(calls)==1
snapshot=app.session_state['records'][app.session_state['selected_analysis']]
np.testing.assert_array_equal(snapshot['original'][np.isfinite(snapshot['original'])],snapshot['reconstruction'][np.isfinite(snapshot['original'])])
button('Revisar regiões deste intervalo')
assert app.radio(key='module').value=='Central de revisão'
assert len([b for b in app.button if b.label=='Restaurar imagens relacionadas'])==1
select('Situação da revisão','Revisado')
next(t for t in app.text_area if t.label=='Observação').set_value('Inspeção de teste - exportar observação')
next(t for t in app.text_area if t.label=='Decisão manual').set_value('Requer checagem independente')
button('Salvar revisão na sessão')
module('Relatórios');button('Preparar relatório PDF e matrizes')
assert app.session_state['exports']['pdf'].startswith(b'%PDF')
Path('output/pdf').mkdir(parents=True,exist_ok=True)
Path('output/pdf/inspecao-validada.pdf').write_bytes(app.session_state['exports']['pdf'])
module('Configurações e governança')
module('Validação de modelos');button('Executar experimento')
next(r for r in app.radio if r.label=='Política de revisão').set_value('Ajustar manualmente').run();clean()
next(sl for sl in app.slider if sl.label=='Limiar do sinal para revisão').set_value(0.).run();clean()
assert app.metric[1].value=='0'
assert 'Não aplicável' in str(app.table[0].value)
next(r for r in app.radio if r.label=='Comparação científica').set_value('OpenCV e CNN').run();clean()
next(c for c in app.checkbox if c.label=='Carregar gráficos técnicos').set_value(True).run();clean()
next(c for c in app.checkbox if c.label=='Abrir mapas de erro e divergência').set_value(True).run();clean()
assert len(calls)==1
print('All seven modules, natural inference cache, notes, exports, validation and zero coverage OK',flush=True)
Path('VALIDATION_RESULTS.json').write_text(json.dumps({'model_sha':bundle.commit_sha,'seconds':round(time.perf_counter()-started,2),
    'natural_inferences_with_policy_and_contrast_changes':len(calls),'experiments':results},indent=2),encoding='utf-8')
print('PASS',round(time.perf_counter()-started,2),'seconds',flush=True)
