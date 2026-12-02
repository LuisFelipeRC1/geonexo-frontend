"""Real WAID/model and three-tab Streamlit smoke test. Run manually with network access."""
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


os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
started=time.perf_counter()
bundle=download_model_bundle('LuisFelipeRC/geonexo-models',token=False,cache_dir='.cache/huggingface')
model=load_model(bundle.weights_path,architecture=bundle.metadata['architecture'])
import torch
torch.set_num_threads(1)
results=[]
for well_id in WELLS:
    well=load_demo_catalog('.cache/waid',well_id)[well_id]
    assert np.isfinite(well.values).all()
    for kind in ('blocks','stripes','scattered'):
        lab=evaluate_interval(well,model,well.depth[:64],well.values[:64],0,kind,.18,7)
        reports=[]
        for threshold in (0.,.08,.2):
            report=policy_metrics(lab,threshold)
            reviewed=np.asarray(review_lab_result(lab,threshold)['reconstruction'],float)
            masked=np.asarray(lab['masked'],float)
            np.testing.assert_array_equal(reviewed[np.isfinite(masked)],masked[np.isfinite(masked)])
            if report['accepted']==0:
                assert report['after']['model'] is None
                assert report['after']['baseline'] is None
            reports.append(report)
        results.append({'well':well_id,'mask':kind,'policies':reports})

app=AppTest.from_file('app.py',default_timeout=120).run()
def clean():
    assert not app.exception and not app.error,(app.exception,app.error)
def tab(name):
    app.radio(key='mvp_tab').set_value(name).run();clean()
def select(name,value):
    next(item for item in app.selectbox if item.label==name).set_value(value).run();clean()
def button(name):
    next(item for item in app.button if item.label==name).click().run();clean()

clean()
assert app.radio(key='mvp_tab').value=='Reconstrução'
assert len(app.get('plotly_chart'))==1
select('Tipo de análise','Imagem original')
assert len(app.get('plotly_chart'))==1
assert not any(item.label=='Executar reconstrução' for item in app.button)
tab('Produtividade')
assert len(app.get('plotly_chart'))==2
button('Relatório');button('Preparar PDF e matrizes')
assert app.session_state['mvp_exports']['pdf'].startswith(b'%PDF')

tab('Reconstrução')
select('Poço selecionado','antilope37')
select('Arquivo acústico','AMP09')
select('Tipo de análise','Lacuna natural')
assert len(app.get('plotly_chart'))==1
button('Executar reconstrução')
snapshot=next(iter(app.session_state['mvp_results'].values()))
assert snapshot['lab'] is None
tab('Incerteza')
assert any(item.label=='Política de revisão' for item in app.radio)
app.radio(key='mvp_policy').set_value('Mais revisão').run();clean()
tab('Produtividade')
assert any(item.label=='Fila de revisão' for item in app.selectbox)
button('Relatório');button('Preparar PDF e matrizes')
assert app.session_state['mvp_exports']['pdf'].startswith(b'%PDF')

tab('Reconstrução')
select('Poço selecionado','tatu22')
select('Arquivo acústico','AMP00')
select('Tipo de análise','Lacuna simulada')
button('Executar análise')
assert len(app.get('plotly_chart'))==1
lab=next(item['lab'] for item in app.session_state['mvp_results'].values() if item['lab'] is not None)
assert int(np.asarray(lab['artificial_mask'],bool).sum())==2105
tab('Incerteza')
assert any(item.label=='Limiar do sinal para revisão' for item in app.slider)
app.radio(key='mvp_policy').set_value('Limiar manual').run();clean()
next(item for item in app.slider if item.label=='Limiar do sinal para revisão').set_value(0.).run();clean()
assert any('não aplicáveis' in str(item.value).lower() for item in app.caption)

Path('VALIDATION_RESULTS.json').write_text(json.dumps({'model_sha':bundle.commit_sha,
    'seconds':round(time.perf_counter()-started,2),'experiments':results},indent=2),encoding='utf-8')
print('PASS: 15 real experiments, zero coverage, 3 tabs, natural reconstruction, reports',round(time.perf_counter()-started,2),'s')
