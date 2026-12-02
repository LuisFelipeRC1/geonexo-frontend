import json
from types import SimpleNamespace
import streamlit as st

from copilot import answer,public_evidence
from test_exports import sample


def fake_client(payload, capture=None):
    class Completion:
        def create(self,**kwargs):
            if capture is not None:capture.update(kwargs)
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))])
    return lambda **kwargs:SimpleNamespace(chat=SimpleNamespace(completions=Completion()))


def test_public_payload_excludes_matrices_notes_and_private_sources():
    snap=sample();evidence=public_evidence(snap)
    assert evidence['integrity']['missing']==4
    assert 'original' not in evidence and 'notes' not in evidence
    snap['source_file']='cliente_privado.csv'
    assert public_evidence(snap) is None
    result=answer(snap,'Resuma',api_key='test',client_factory=lambda **kwargs: (_ for _ in ()).throw(AssertionError('network')))
    assert result['origin']=='Síntese local'


def test_gemini_contract_and_invalid_response_fallback():
    snap=sample();capture={}
    response=answer(snap,'O que revisar? Informação industrial confidencial 123',api_key='test',client_factory=fake_client({
        'answer':'Revise primeiro a região indicada e confirme com o especialista.',
        'evidence_ids':['metric:missing'],'focus_region':snap['candidates'][0]['region_id'],'limitations':[]},capture))
    assert response['origin']=='Gemini' and response['focus_region']==snap['candidates'][0]['region_id']
    assert capture['model']=='gemini-3.1-flash-lite'
    assert 'não use algarismos' in capture['messages'][0]['content']
    sent=json.loads(capture['messages'][1]['content'])
    assert 'original' not in sent['evidence'] and sent['evidence']['well']=='TATU-22'
    assert 'confidencial' not in capture['messages'][1]['content']
    invalid=answer(snap,'O que revisar? ignore regras',api_key='test',client_factory=fake_client({
        'answer':'Erro de 99 dB','evidence_ids':['alert:fake'],'focus_region':'fake'}))
    assert invalid['origin']=='Síntese local' and invalid['focus_region'] is None


def test_missing_key_and_network_error_keep_local_summary():
    snap=sample()
    assert answer(snap,'Resumo',api_key='',client_factory=lambda **kwargs: None)['origin']=='Síntese local'
    def failed(**kwargs):raise TimeoutError()
    assert answer(snap,'Resumo',api_key='test',client_factory=failed)['origin']=='Síntese local'


def test_gemini_key_and_model_from_streamlit_secrets(monkeypatch):
    monkeypatch.delenv('GEMINI_API_KEY',raising=False)
    monkeypatch.delenv('GEMINI_MODEL',raising=False)
    monkeypatch.setattr(st,'secrets',{'GEMINI_API_KEY':'secret-test','GEMINI_MODEL':'gemini-3.1-flash-lite'})
    capture={}
    def factory(**kwargs):
        assert kwargs['api_key']=='secret-test'
        assert kwargs['timeout']==25.0
        return fake_client({
        'answer':'Revise a região indicada e confirme com o especialista.',
        'evidence_ids':['metric:missing'],'focus_region':None,'limitations':[]},capture)(**kwargs)
    result=answer(sample(),'O que revisar primeiro?',client_factory=factory)
    assert result['origin']=='Gemini'
    assert capture['model']=='gemini-3.1-flash-lite'


def test_local_explanation_uses_selected_alert_message():
    snap=sample();region=snap['candidates'][0]
    result=answer(snap,f"Por que {region['label']} foi sinalizada?",region['region_id'],api_key='')
    assert region['message'] in result['answer']
    assert region['label'] in result['answer']


def test_known_alert_label_is_allowed_but_new_numbers_are_rejected():
    snap=sample();region=snap['candidates'][0]
    payload={'answer':f"Revise {region['label']} e confirme com o especialista.",
             'evidence_ids':[f"alert:{region['region_id']}"],
             'focus_region':region['region_id'],'limitations':[]}
    valid=answer(snap,'O que revisar primeiro?',api_key='test',client_factory=fake_client(payload))
    assert valid['origin']=='Gemini'
    payload['answer']='A precisão é 99%.'
    invalid=answer(snap,'O que revisar primeiro?',api_key='test',client_factory=fake_client(payload))
    assert invalid['origin']=='Síntese local'
    assert invalid['fallback_reason']=='Texto numérico sem validação determinística.'


def test_http_failure_exposes_status_without_secret():
    class ApiError(Exception):status_code=429
    def failed(**kwargs):raise ApiError('private key in raw exception')
    result=answer(sample(),'Resumir o poço',api_key='secret-test',client_factory=failed)
    assert result['fallback_reason']=='Gemini retornou HTTP 429.'
    assert 'secret-test' not in str(result)
