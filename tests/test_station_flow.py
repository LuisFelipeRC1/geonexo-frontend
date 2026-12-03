import numpy as np
from streamlit.testing.v1 import AppTest

from geonexo.data import WellImage
import mvp_workspace


def fake_well(wid,natural=False):
    rows=64 if natural else 240
    values=np.arange(rows*180,dtype=float).reshape(rows,180)/100
    if natural:values[-2:]=np.nan
    return WellImage(wid,wid.upper(),np.arange(rows,dtype=float)+1000,values,tuple(map(str,range(180))),
                     source='Petrobras WAID · teste')


def start(monkeypatch):
    # These tests exercise the explicit classic/v1 rollback path.
    monkeypatch.setenv('GEONEXO_PREMIUM','0')
    monkeypatch.setattr(mvp_workspace,'cached_well',fake_well)
    def forbidden():raise AssertionError('No model must load during complete or unprocessed inspection')
    monkeypatch.setattr(mvp_workspace,'active_model',forbidden)
    app=AppTest.from_file('app.py',default_timeout=30).run()
    assert not app.exception and not app.error
    return app


def test_three_tabs_start_with_real_experiment_configuration(monkeypatch):
    app=start(monkeypatch)
    assert app.radio(key='mvp_tab').value=='Reconstrução'
    assert [s.value for s in app.selectbox if s.label in ('Poço selecionado','Tipo de análise','Quantidade de linhas')]==['tatu22','Lacuna simulada',64]
    assert len(app.get('plotly_chart'))==1
    assert any(b.label=='Executar análise' for b in app.button)
    assert not any(r.label=='Ambiente de trabalho' for r in app.radio)


def test_complete_and_natural_modes_do_not_infer_early(monkeypatch):
    app=start(monkeypatch)
    next(s for s in app.selectbox if s.label=='Tipo de análise').set_value('Imagem original').run()
    assert len(app.get('plotly_chart'))==1
    assert not any(b.label=='Executar reconstrução' for b in app.button)
    app.radio(key='mvp_tab').set_value('Incerteza').run()
    assert not any(r.label=='Política de revisão' for r in app.radio)
    app.radio(key='mvp_tab').set_value('Reconstrução').run()
    next(s for s in app.selectbox if s.label=='Poço selecionado').set_value('antilope37').run()
    next(s for s in app.selectbox if s.label=='Arquivo acústico').set_value('AMP09').run()
    next(s for s in app.selectbox if s.label=='Tipo de análise').set_value('Lacuna natural').run()
    assert not app.exception and not app.error
    assert any(b.label=='Executar reconstrução' for b in app.button)
    assert any('360 posições sem medição' in i.value for i in app.info)


def test_imported_well_uses_same_selector_and_can_be_removed(monkeypatch):
    app=start(monkeypatch)
    imported=fake_well('import-seap')
    imported=WellImage(imported.well_id,'SEAP-01',imported.depth,imported.values,imported.azimuth_index,
                       source='Arquivo importado na sessão',value_unit='não informada')
    app.session_state['mvp_imports']={'import-seap':{'name':'SEAP-01','files':{'hash-1':{'name':'amp.csv','well':imported,'sha':'hash-1'}}}}
    app.session_state['mvp_pending_well']='import-seap'
    app.session_state['mvp_pending_source']='hash-1'
    app.session_state['mvp_pending_mode']='Imagem original'
    app.run()
    assert not app.exception and not app.error
    assert next(s for s in app.selectbox if s.label=='Poço selecionado').value=='import-seap'
    assert next(s for s in app.selectbox if s.label=='Arquivo acústico').value=='hash-1'
    assert len(app.get('plotly_chart'))==1
    next(b for b in app.button if b.label=='Remover arquivo importado').click().run()
    assert not app.exception and not app.error
    assert not app.session_state['mvp_imports']


def test_available_layers_follow_processing_state():
    from station_presentation import station_modes
    assert 'Comparação lado a lado' not in station_modes(False,False)
    assert 'Previsão bruta' not in station_modes(True,False)
    assert 'Previsão bruta' in station_modes(True,True)
