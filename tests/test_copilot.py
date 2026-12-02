import json
from types import SimpleNamespace
import pytest
import streamlit as st
import numpy as np

from copilot import answer,local_answer,local_evidence,public_evidence
from copilot import _comparison, _intent, _model_signals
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
        assert kwargs['timeout'] <= 8.0
        assert kwargs['max_retries']==0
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
    assert region['label'] in valid['answer']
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


def _payload(region_id=None, evidence_id='metric:missing'):
    return {
        'answer':'Revise a evidência indicada e confirme com o especialista.',
        'evidence_ids':[evidence_id],
        'focus_region':region_id,
        'limitations':[],
    }


def test_http_503_retries_once_then_succeeds(monkeypatch):
    monkeypatch.setattr('copilot.time.sleep', lambda _: None)
    calls=[]

    class ApiError(Exception):
        status_code=503

    class Completion:
        def create(self, **kwargs):
            calls.append(kwargs)
            if len(calls)==1: raise ApiError('temporary')
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(_payload())))])

    client=lambda **kwargs:SimpleNamespace(chat=SimpleNamespace(completions=Completion()))
    result=answer(sample(),'Como está o polo?',api_key='test',client_factory=client)
    assert result['origin']=='Gemini'
    assert len(calls)==2


def test_http_503_persistent_falls_back_after_one_retry(monkeypatch):
    monkeypatch.setattr('copilot.time.sleep', lambda _: None)
    calls=[]

    class ApiError(Exception):
        status_code=503

    class Completion:
        def create(self, **kwargs):
            calls.append(kwargs)
            raise ApiError('temporary')

    client=lambda **kwargs:SimpleNamespace(chat=SimpleNamespace(completions=Completion()))
    result=answer(sample(),'Resuma a inspeção',api_key='test',client_factory=client)
    assert result['origin']=='Síntese local'
    assert result['fallback_reason']=='Gemini retornou HTTP 503.'
    assert len(calls)==2


@pytest.mark.parametrize('status',[502,504])
def test_http_502_and_504_retry_once(monkeypatch,status):
    monkeypatch.setattr('copilot.time.sleep', lambda _: None)
    calls=[]

    class ApiError(Exception):
        status_code=status

    class Completion:
        def create(self, **kwargs):
            calls.append(kwargs)
            if len(calls)==1: raise ApiError('temporary')
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(_payload())))])

    client=lambda **kwargs:SimpleNamespace(chat=SimpleNamespace(completions=Completion()))
    result=answer(sample(),'O que posso concluir?',api_key='test',client_factory=client)
    assert result['origin']=='Gemini' and len(calls)==2


def test_http_429_respects_retry_after_when_within_budget(monkeypatch):
    monkeypatch.setattr('copilot.time.sleep', lambda delay: sleeps.append(delay))
    sleeps=[]
    calls=[]

    class ApiError(Exception):
        status_code=429
        response=SimpleNamespace(headers={'Retry-After':'0.5'})

    class Completion:
        def create(self, **kwargs):
            calls.append(kwargs)
            if len(calls)==1: raise ApiError('limited')
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(_payload())))])

    client=lambda **kwargs:SimpleNamespace(chat=SimpleNamespace(completions=Completion()))
    result=answer(sample(),'O que posso concluir?',api_key='test',client_factory=client)
    assert result['origin']=='Gemini'
    assert len(calls)==2 and sleeps==[0.5]


def test_http_429_retry_after_beyond_budget_falls_back_without_wait(monkeypatch):
    monkeypatch.setattr('copilot.time.sleep', lambda _: pytest.fail('must not sleep'))
    calls=[]

    class ApiError(Exception):
        status_code=429
        response=SimpleNamespace(headers={'Retry-After':'60'})

    class Completion:
        def create(self, **kwargs):
            calls.append(kwargs)
            raise ApiError('limited')

    client=lambda **kwargs:SimpleNamespace(chat=SimpleNamespace(completions=Completion()))
    result=answer(sample(),'Resumir',api_key='test',client_factory=client)
    assert result['origin']=='Síntese local'
    assert len(calls)==1


def test_timeout_and_connection_failures_are_retried_once(monkeypatch):
    monkeypatch.setattr('copilot.time.sleep', lambda _: None)
    for failure in (TimeoutError(), ConnectionError()):
        calls=[]

        class Completion:
            def create(self, **kwargs):
                calls.append(kwargs)
                raise failure

        client=lambda **kwargs:SimpleNamespace(chat=SimpleNamespace(completions=Completion()))
        result=answer(sample(),'Como está o poço?',api_key='test',client_factory=client)
        assert result['origin']=='Síntese local'
        assert len(calls)==2


def test_authentication_failure_is_not_retried():
    calls=[]

    class ApiError(Exception):
        status_code=401

    class Completion:
        def create(self, **kwargs):
            calls.append(kwargs)
            raise ApiError('secret not to expose')

    client=lambda **kwargs:SimpleNamespace(chat=SimpleNamespace(completions=Completion()))
    result=answer(sample(),'Resuma',api_key='test',client_factory=client)
    assert len(calls)==1
    assert result['fallback_reason']=='Gemini retornou HTTP 401.'
    assert 'secret not to expose' not in str(result)


def test_invalid_json_empty_response_and_invalid_evidence_fall_back():
    class Completion:
        def __init__(self, content): self.content=content
        def create(self, **kwargs):
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=self.content))])

    def factory(content):
        return lambda **kwargs:SimpleNamespace(chat=SimpleNamespace(completions=Completion(content)))

    for content in (
        'not-json',
        '',
        json.dumps(_payload(evidence_id='metric:not-real')),
        json.dumps(_payload(evidence_id='')),
    ):
        result=answer(sample(),'Pergunta qualquer',api_key='test',client_factory=factory(content))
        assert result['origin']=='Síntese local'
        assert result['fallback_reason']=='Resposta Gemini incompatível com o contrato.'


def test_informal_and_typo_questions_map_to_contextual_intents():
    evidence=local_evidence(sample())
    polo=local_answer(evidence,'Como está o polo?')
    typo=local_answer(evidence,'O que devo revisarr primeiro?')
    region=local_answer(evidence,'Qual região merece mais atenção?')
    assert 'intervalo contém' in polo['answer']
    assert 'próximo passo operacional' in typo['answer']
    assert 'próximo passo operacional' in region['answer']
    assert typo['recommended_actions'][0]['region_id']==evidence['alerts'][0]['id']


def test_local_fallback_answers_comparison_and_exact_tie():
    snapshot=sample()
    snapshot['reference']=np.ones_like(snapshot['original'])
    snapshot['experimental_metrics']={
        'baseline':{'mae':0.2,'rmse':0.3,'pixels':4},
        'model':{'mae':0.2,'rmse':0.25,'pixels':4},
    }
    evidence=local_evidence(snapshot)
    tied=local_answer(evidence,'Qual método apresentou menor erro?')
    assert 'empataram' in tied['answer']
    snapshot['experimental_metrics']['model']['mae']=0.4
    lower=local_answer(local_evidence(snapshot),'O OpenCV foi melhor?')
    assert 'OpenCV apresentou menor MAE' in lower['answer']


def test_method_comparison_does_not_claim_error_without_reference():
    snapshot=sample()
    snapshot['experimental_metrics']={
        'baseline':{'mae':0.1},'model':{'mae':0.2},
    }
    response=local_answer(local_evidence(snapshot),'Qual método foi melhor?')
    assert 'não há referência verdadeira' in response['answer'].casefold()


def test_invalid_and_missing_alert_ids_never_become_focus_actions():
    snapshot=sample()
    invalid=local_answer(local_evidence(snapshot),'Por que esta região foi sinalizada?','not-an-alert')
    assert invalid['focus_region'] is None
    assert 'Não há alerta correspondente' in invalid['answer']
    snapshot['candidates']=[]
    absent=local_answer(local_evidence(snapshot),'Por que esta região foi sinalizada?')
    assert absent['focus_region'] is None
    assert 'Não há alerta correspondente' in absent['answer']


def test_v1_and_optional_v2_fields_are_described_dynamically():
    snapshot=sample()
    v1=local_evidence(snapshot)
    assert v1['model_signals']['model_version']=='v1'
    assert 'risk_db' not in v1['model_signals']
    snapshot.update({
        'model':{'version':'unet-v2'},
        'risk_db':np.full_like(snapshot['original'],1.25),
        'high_risk_mask':np.eye(*snapshot['original'].shape,dtype=bool),
        'acquisition_suspect_mask':np.zeros_like(snapshot['original'],dtype=bool),
        'reconstruction_class':np.zeros_like(snapshot['original'],dtype=int),
        'recommended_thresholds':{'review':0.2},
        'interpolation_metrics':{'mae':0.4,'rmse':0.6},
    })
    v2=local_evidence(snapshot)
    assert v2['model_signals']['model_version']=='unet-v2'
    assert v2['model_signals']['risk_db']['meaning'].startswith('erro absoluto esperado')
    assert v2['model_signals']['risk_db']['mean_db']==1.25
    assert v2['model_signals']['risk_db']['populations']['missing_positions']['count']==4
    assert v2['model_signals']['risk_db']['populations']['retained_estimates']['count']==3
    assert v2['model_signals']['risk_db']['populations']['open_estimates']['count']==1
    assert v2['model_signals']['high_risk_mask']['count']==16
    assert v2['model_signals']['recommended_thresholds']=={'review':0.2}
    assert 'metric:risk_db_mean' in v2['_model_metric_values']


def test_v2_comparison_uses_active_model_name_not_a_fixed_v1_label():
    snapshot=sample()
    snapshot['reference']=np.ones_like(snapshot['original'])
    snapshot['model']={'version':'unet-v2'}
    snapshot['experimental_metrics']={
        'baseline':{'mae':0.5},
        'model':{'mae':0.3},
    }
    response=local_answer(local_evidence(snapshot),'Qual método apresentou menor erro?')
    assert 'modelo unet-v2' in response['answer']
    assert 'CNN v1' not in response['answer']


def test_imported_files_stay_local_and_response_contract_is_backward_compatible():
    snapshot=sample()
    snapshot['source_file']='private_client.csv'
    result=answer(
        snapshot,'O que devo revisar?',api_key='test',
        client_factory=lambda **kwargs:pytest.fail('private file must not call Gemini'),
    )
    assert result['origin']=='Síntese local'
    assert result['fallback_reason']=='Arquivo próprio: nenhum dado enviado ao Gemini.'
    assert {'answer','evidence_ids','focus_region','limitations','origin'} <= result.keys()
    assert {'summary','findings','recommended_actions','evidence_values'} <= result.keys()


def test_full_image_and_zero_coverage_have_distinct_local_explanations():
    snapshot=sample()
    snapshot['integrity'].update({
        'measured':320,'missing':0,'accepted':0,'open':0,'coverage_gap_percent':None,
    })
    full=local_answer(local_evidence(snapshot),'Como está o poço?')
    assert 'não apresenta lacunas' in full['answer']
    snapshot['integrity'].update({
        'missing':4,'accepted':0,'open':4,'coverage_gap_percent':0.0,
    })
    zero=local_answer(local_evidence(snapshot),'Posso confiar nessa reconstrução?')
    assert '0,00% de cobertura' in zero['answer']
    assert 'não mede precisão' in zero['answer']


def test_open_regions_question_is_not_mistaken_for_an_alert_explanation():
    response=local_answer(local_evidence(sample()),'Por que existem regiões em aberto?')
    assert 'deixou 1 estimativa em aberto' in response['answer']
    assert 'motivo específico' in response['answer']


def test_risk_db_excludes_measured_pixels_and_summarizes_only_available_masks():
    snapshot=sample()
    risk=np.zeros_like(snapshot['original'])
    risk[~np.isfinite(snapshot['original'])]=np.array([2.0,2.0,2.0,6.0])
    snapshot['risk_db']=risk
    evidence=local_evidence(snapshot)
    populations=evidence['model_signals']['risk_db']['populations']
    assert populations['missing_positions']=={'mean_db':3.0,'max_db':6.0,'count':4}
    assert populations['retained_estimates']=={'mean_db':2.0,'max_db':2.0,'count':3}
    assert populations['open_estimates']=={'mean_db':6.0,'max_db':6.0,'count':1}


def test_risk_db_does_not_invent_retained_or_open_masks():
    snapshot=sample()
    snapshot.pop('estimated_mask')
    snapshot.pop('abstained_mask')
    snapshot['risk_db']=np.ones_like(snapshot['original'])
    signals,_=_model_signals(snapshot)
    assert set(signals['risk_db']['populations'])=={'missing_positions'}


def test_comparison_includes_interpolation_only_with_matching_reference_pixels():
    metrics={
        'baseline':{'mae':0.4,'pixels':4},
        'model':{'mae':0.3,'pixels':4},
        'interpolation':{'mae':0.2,'pixels':4},
    }
    evidence={'reference_available':True,'reference_error_metrics':metrics,'model_signals':{'model_version':'v2'}}
    result,ids=_comparison(evidence)
    assert 'interpolação bidirecional apresentou menor MAE' in result
    assert 'metric:reference_interpolation_mae' in ids
    metrics['interpolation']['pixels']=8
    result,ids=_comparison(evidence)
    assert 'mesmo número de pixels' in result
    assert ids==[]


def test_interpolation_ties_are_reported_without_declaring_a_unique_winner():
    metrics={
        'baseline':{'mae':0.2,'pixels':5},
        'model':{'mae':0.3,'pixels':5},
        'interpolation':{'mae':0.2,'pixels':5},
    }
    evidence={'reference_available':True,'reference_error_metrics':metrics,'model_signals':{}}
    result,ids=_comparison(evidence)
    assert 'OpenCV e interpolação bidirecional empataram no menor MAE' in result
    assert len(ids)==3


def test_selected_alert_outside_first_twelve_is_sent_and_preserved_in_reply():
    snapshot=sample()
    base=snapshot['candidates'][0]
    candidates=[]
    for index in range(15):
        candidate=dict(base)
        candidate['region_id']=f'region-{index:02d}'
        candidate['label']=f'R{index+1:02d}'
        candidates.append(candidate)
    snapshot['candidates']=candidates
    selected=candidates[-1]
    capture={}
    response=answer(
        snapshot,'Por que este alerta foi sinalizado?',selected['region_id'],api_key='test',
        client_factory=fake_client({
            'answer':f"Revise {selected['label']} com apoio dos indicadores.",
            'evidence_ids':[f"alert:{selected['region_id']}"],
            'focus_region':selected['region_id'],'limitations':[],
        },capture),
    )
    request=json.loads(capture['messages'][1]['content'])
    alert_ids=[alert['id'] for alert in request['evidence']['alerts']]
    assert len(alert_ids)==12
    assert selected['region_id'] in alert_ids
    assert response['focus_region']==selected['region_id']
    assert selected['label'] in response['answer']


def test_gemini_evidence_values_are_deterministic_for_selected_evidence():
    snapshot=sample()
    result=answer(
        snapshot,'Resuma o intervalo',api_key='test',
        client_factory=fake_client({
            'answer':'A inspeção mantém evidências para revisão especializada.',
            'evidence_ids':['metric:missing','metric:accepted'],
            'focus_region':None,'limitations':[],
        }),
    )
    assert result['evidence_values']['metric:missing']==4
    assert result['evidence_values']['metric:accepted']==3
    assert all(key in result['evidence_ids'] for key in result['evidence_values'])


@pytest.mark.parametrize('question',[
    'Qual alerta devo revisar primeiro?',
    'Tem algum alerta pra olhar antes?',
    'Qual região merece mais atenção?',
])
def test_ambiguous_alert_review_prompts_are_classified_as_priority(question):
    assert _intent(question)=='priority'


@pytest.mark.parametrize('question',[
    'Resuma a inspeção',
    'Qual método foi melhor?',
    'O que ainda não sabemos?',
    'Por que esta região foi sinalizada?',
    'O que devo revisar primeiro?',
])
def test_recommended_actions_have_a_consistent_optional_region_contract(question):
    response=local_answer(local_evidence(sample()),question)
    assert response['recommended_actions']
    for action in response['recommended_actions']:
        assert isinstance(action['text'],str) and action['text']
        assert isinstance(action['evidence_ids'],list)
        assert 'region_id' not in action or action['region_id'] in {
            alert['id'] for alert in local_evidence(sample())['alerts']
        }
