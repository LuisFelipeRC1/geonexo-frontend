import numpy as np
from streamlit.testing.v1 import AppTest
from geonexo.data import WellImage
import runtime
from station_presentation import station_modes


def fake_well(wid,natural=False):
    rows=64 if natural else 240
    values=np.arange(rows*180,dtype=float).reshape(rows,180)/100
    if natural:values[-2:]=np.nan
    return WellImage(wid,wid.upper(),np.arange(rows,dtype=float)+1000,values,tuple(map(str,range(180))))


def start(monkeypatch):
    monkeypatch.setattr(runtime,'cached_well',fake_well)
    def forbidden():raise AssertionError('No model must load during complete or unprocessed inspection')
    monkeypatch.setattr(runtime,'active_model',forbidden)
    app=AppTest.from_file('app.py',default_timeout=30)
    app.session_state['module']='Estação de análise'
    app.run()
    assert not app.exception and not app.error
    return app


def test_complete_interval_has_one_image_no_reconstruction_controls(monkeypatch):
    app=start(monkeypatch)
    assert len(app.get('plotly_chart'))==1
    assert not any(b.label=='Executar reconstrução' for b in app.button)
    assert not any(r.label=='Política de revisão' for r in app.radio)
    layer=next(s for s in app.selectbox if s.label=='Camada de inspeção')
    assert layer.value=='Original' and layer.options==['Original','Desvios acústicos']
    assert any('nenhuma reconstrução necessária' in c.value for c in app.caption)
    assert any(b.label=='Investigar regiões atípicas' for b in app.button)


def test_natural_interval_and_module_handoffs_preserve_exact_snapshot(monkeypatch):
    app=start(monkeypatch)
    a=app.session_state['selected_analysis']
    next(b for b in app.button if b.label=='Exportar análise').click().run()
    assert next(s for s in app.selectbox if s.label=='Inspeção da sessão').value==a
    app.radio(key='module').set_value('Estação de análise').run()
    next(s for s in app.selectbox if s.label=='Poço').set_value('antilope37').run()
    next(s for s in app.selectbox if s.label=='Arquivo acústico').set_value('AMP09').run()
    assert not app.exception and not app.error
    b=app.session_state['selected_analysis'];snap=app.session_state['records'][b]
    assert b!=a and snap['well_id']=='antilope37' and snap['integrity']['missing']==360
    assert snap['reconstruction_performed'] is False
    assert next(s for s in app.selectbox if s.label=='Camada de inspeção').value=='Lacunas na fonte'
    assert any(button.label=='Executar reconstrução' for button in app.button)
    next(button for button in app.button if button.label=='Revisar regiões deste intervalo').click().run()
    assert next(s for s in app.selectbox if s.label=='Inspeção da sessão').value==b
    copilot=next(e for e in app.expander if e.label.startswith('GeoNexo Copilot'))
    assert any('Síntese automática local' in c.value for c in app.caption)
    assert copilot is not None
    next(button for button in app.button if button.label=='Resumir o poço').click().run()
    assert app.session_state['copilot-response-'+b]['origin']=='Síntese local'
    next(button for button in app.button if button.label=='Usar síntese revisada no relatório').click().run()
    assert not app.exception and not app.error
    assert app.session_state['copilot-report-selection-'+b]['origin']=='Síntese local'
    next(t for t in app.text_area if t.label=='Observação').set_value('Contexto AMP09')
    next(button for button in app.button if button.label=='Salvar revisão na sessão').click().run()
    app.radio(key='module').set_value('Relatórios').run()
    assert any('Parecer do Copilot selecionado' in c.value for c in app.caption)
    next(s for s in app.selectbox if s.label=='Inspeção da sessão').set_value(a).run()
    app.radio(key='module').set_value('Estação de análise').run()
    next(button for button in app.button if button.label=='Exportar análise').click().run()
    assert next(s for s in app.selectbox if s.label=='Inspeção da sessão').value==b
    assert app.session_state['context']=={'well_id':'antilope37','natural':True,'start':0,'count':64}
    assert not app.exception and not app.error


def test_available_layers_follow_processing_state():
    assert 'Comparação lado a lado' not in station_modes(False,False)
    assert 'Previsão bruta' not in station_modes(True,False)
    assert 'Previsão bruta' in station_modes(True,True)
