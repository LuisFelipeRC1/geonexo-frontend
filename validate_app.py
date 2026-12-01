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
original_evaluate=service.evaluate_interval
calls=[]
def counted_evaluate(*args,**kwargs):
    calls.append(1)
    return original_evaluate(*args,**kwargs)
service.evaluate_interval=counted_evaluate
app=AppTest.from_file('app.py',default_timeout=90).run()
assert not app.exception, app.exception
assert next(r for r in app.radio if r.label == 'Política de revisão').value == 'Maior cobertura'
interaction_start=time.perf_counter()
next(r for r in app.radio if r.label == 'Política de revisão').set_value('Mais revisão').run()
interaction_seconds=time.perf_counter()-interaction_start
assert not app.exception, app.exception
assert '1,979' in app.metric[2].value, app.metric[2].value
for toggle in app.toggle:
    if toggle.label == 'Revelar o original guardado':
        toggle.set_value(True).run()
next(c for c in app.checkbox if c.label=='Carregar gráficos técnicos').set_value(True).run()
next(c for c in app.checkbox if c.label=='Abrir mapas de erro e divergência').set_value(True).run()
assert not app.exception, app.exception
assert len(calls)==1, calls
next(r for r in app.radio if r.label=='Política de revisão').set_value('Ajustar manualmente').run()
next(s for s in app.slider if s.label=='Limiar do sinal para revisão').set_value(0.).run()
assert not app.exception, app.exception
assert app.metric[1].value=='0'
assert 'Não aplicável' in str(app.table[0].value)
assert 'Nenhuma estimativa' in str(app.info) or any('nenhuma estimativa' in i.value.lower() for i in app.info)
for mode in ['Explorar imagem','IA e incerteza','Alertas','GeoNexo Lab']:
    app.radio(key='workspace').set_value(mode).run()
    assert not app.exception, (mode,app.exception)
    print('UI',mode,'OK',flush=True)
# Changing wells and masks through the actual form.
next(s for s in app.selectbox if s.label == 'Poço').set_value('botorosa47')
next(s for s in app.selectbox if s.label == 'Formato da lacuna').set_value('stripes')
next(b for b in app.button if b.label=='Executar experimento').click().run()
assert not app.exception, app.exception
print('UI form BOTOROSA-47 / faixas OK',flush=True)
# Genuine terminal gap, separate from synthetic experiments and without reference errors.
app.radio(key='workspace').set_value('IA e incerteza').run()
next(t for t in app.toggle if t.label=='Ver lacuna natural · ANTILOPE-37').set_value(True).run(timeout=120)
assert not app.exception and not app.error, (app.exception,app.error)
assert sum(int(m.value.replace(',','')) for m in app.metric)==360
next(s for s in app.slider if s.label=='Limiar do sinal para revisão').set_value(0.).run()
assert app.metric[0].value=='0' and app.metric[1].value=='360'
next(s for s in app.slider if s.label=='Limiar do sinal para revisão').set_value(.3).run()
assert not app.exception, app.exception
print('Real terminal gap / threshold reuse OK',flush=True)
# A fresh no-gap / alerts session must not request any weights.
import streamlit as st
import geonexo.model_hub as hub
st.cache_resource.clear()
def forbidden(*args,**kwargs):
    raise AssertionError('Complete-image and alerts modes must not load weights')
hub.download_model_bundle=forbidden
for mode in ['IA e incerteza','Alertas']:
    fresh=AppTest.from_file('app.py',default_timeout=60)
    fresh.session_state['workspace']=mode
    fresh.run()
    assert not fresh.exception and not fresh.error, (mode,fresh.exception,fresh.error)
    if mode=='Alertas':
        assert len([b for b in fresh.button if b.label=='Restaurar imagens relacionadas'])==1
        assert not any(b.label=='Restaurar imagem completa' for b in fresh.button)
        next(s for s in fresh.selectbox if s.label=='Localizar alerta').set_value(1).run()
        next(b for b in fresh.button if b.label=='Localizar na imagem').click().run()
        assert not fresh.exception, fresh.exception
    print('Fresh no-model session',mode,'OK',flush=True)
Path('VALIDATION_RESULTS.json').write_text(json.dumps({'model_sha':bundle.commit_sha,'seconds':round(time.perf_counter()-started,2),'cached_policy_seconds':round(interaction_seconds,3),'lab_inferences_before_changing_interval':1,'experiments':results},indent=2),encoding='utf-8')
print('PASS',round(time.perf_counter()-started,2),'seconds',flush=True)
