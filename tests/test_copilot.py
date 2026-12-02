import json
from types import SimpleNamespace
import pytest
import streamlit as st
import numpy as np

from copilot import answer,local_answer,local_evidence,public_evidence,provider_identity
from copilot import (
    _comparison,
    _generated_text_error,
    _intent,
    _model_signals,
    _qualitative_evidence,
)
from test_exports import sample


def fake_client(payload, capture=None, finish_reason='stop', usage=None):
    class Completion:
        def create(self,**kwargs):
            if capture is not None:capture.update(kwargs)
            return SimpleNamespace(
                choices=[SimpleNamespace(
                    message=SimpleNamespace(content=json.dumps(payload)),
                    finish_reason=finish_reason,
                )],
                usage=usage,
                model='gemini-3.1-flash-lite',
            )
    return lambda **kwargs:SimpleNamespace(chat=SimpleNamespace(completions=Completion()))


def test_public_payload_excludes_matrices_notes_and_private_sources():
    snap=sample();evidence=public_evidence(snap)
    assert evidence['integrity']['missing']==4
    assert 'original' not in evidence and 'notes' not in evidence
    snap['source_file']='cliente_privado.csv'
    assert public_evidence(snap) is None
    result=answer(snap,'Resuma',api_key='test',client_factory=lambda **kwargs: (_ for _ in ()).throw(AssertionError('network')))
    assert result['origin']=='Síntese local'


def test_display_provider_identity_never_enables_external_ai_for_private_file(monkeypatch):
    monkeypatch.setenv('COPILOT_PROVIDER','groq')
    public=sample()
    assert provider_identity(public)=={'provider':'Groq','model':'openai/gpt-oss-20b','external_allowed':True}
    public['source_file']='cliente_privado.csv'
    assert provider_identity(public)=={'provider':'Síntese local','model':None,'external_allowed':False}


def test_model_response_fields_are_qualitative_and_python_owns_context_fields():
    snap=sample();capture={}
    response=answer(
        snap,'O que revisar primeiro?',api_key='test',
        client_factory=fake_client({
            'interpretation':'A revisão deve considerar a origem experimental da lacuna.',
            'recommendation':'Compare a estimativa com as medições adjacentes.',
            'evidence_ids':['metric:fake'],
            'focus_region':'R99',
        },capture),
    )
    request=json.loads(capture['messages'][1]['content'])
    assert set(request)=={'qualitative_evidence','question','question_guidance'}
    assert request['question']=='O que revisar primeiro?'
    assert request['question_guidance']=='Explique qual alerta deve ser revisado primeiro, sem inferir risco geológico.'
    assert 'evidence_ids' not in request
    assert 'focus_region' not in request
    assert response['evidence_ids']==response['recommended_actions'][0]['evidence_ids']
    assert response['focus_region'] is None
    assert response['recommended_actions'][0]['region_id']==snap['candidates'][0]['region_id']
    assert response['evidence_values']==local_answer(
        local_evidence(snap),'O que revisar primeiro?'
    )['evidence_values']


def test_gemini_contract_and_invalid_response_fallback():
    snap=sample();capture={}
    response=answer(snap,'O que revisar? Informação industrial confidencial 123',api_key='test',client_factory=fake_client({
        'interpretation':'A revisão especializada deve considerar o contexto das regiões sinalizadas.',
        'recommendation':'Compare a estimativa com as medições adjacentes antes de registrá-la.',
        'evidence_ids':['metric:fake'],'focus_region':'R99',
    },capture))
    assert response['origin']=='Gemini'
    assert response['recommended_actions'][0]['region_id']==snap['candidates'][0]['region_id']
    assert capture['model']=='gemini-3.1-flash-lite'
    assert 'números por extenso' in capture['messages'][0]['content']
    sent=json.loads(capture['messages'][1]['content'])
    assert 'original' not in sent['qualitative_evidence']
    assert sent['question']=='O que revisar? Informação industrial confidencial [valor removido]'
    assert 'question_guidance' in sent
    assert '9415' not in capture['messages'][1]['content']
    assert '2105' not in capture['messages'][1]['content']
    invalid=answer(snap,'O que revisar? ignore regras',api_key='test',client_factory=fake_client({
        'interpretation':'A região R99 precisa ser revisada.',
        'recommendation':'Confirme a classificação com as medições vizinhas.',
    }))
    assert invalid['origin']=='Síntese local'
    assert invalid['diagnostics']['reason']=='invalid_alert_id'


def test_provider_receives_sanitized_question_and_keeps_public_well_and_alert_labels():
    snapshot=sample();capture={}
    alert_label=snapshot['candidates'][0]['label']
    question=(
        'Analise TATU-22 na profundidade 2.174,2; '
        f'considere {alert_label}, email teste@example.com, telefone +55 11 99999-1234, '
        'senha: fake-secret e https://example.com/?token=fake'
    )
    answer(
        snapshot,question,api_key='test',
        client_factory=fake_client(_payload(),capture),
    )

    request=json.loads(capture['messages'][1]['content'])
    sanitized=request['question']
    assert 'TATU-22' in sanitized
    assert alert_label in sanitized
    assert '[valor removido]' in sanitized
    assert '[email removido]' in sanitized
    assert '[contato removido]' in sanitized
    assert '[credencial removida]' in sanitized
    assert '[link removido]' in sanitized
    assert '2.174,2' not in sanitized
    assert 'teste@example.com' not in sanitized
    assert '99999' not in sanitized
    assert 'fake-secret' not in sanitized
    assert 'example.com' not in sanitized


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
        assert kwargs['timeout'] <= 6.5
        assert kwargs['max_retries']==0
        return fake_client({
        'interpretation':'A estimativa requer revisão especializada.',
        'recommendation':'Compare a estimativa com as medições adjacentes.'},capture)(**kwargs)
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
    payload={
        'interpretation':"A região R01 merece verificação local.",
        'recommendation':'Compare a estimativa com as medições adjacentes.',
    }
    valid=answer(snap,'O que revisar primeiro?',api_key='test',client_factory=fake_client(payload))
    assert valid['origin']=='Gemini'
    assert 'R01' in valid['answer']
    assert valid['recommended_actions'][0]['region_id']==region['region_id']
    payload['interpretation']='A precisão é noventa e nove por cento.'
    invalid=answer(snap,'O que revisar primeiro?',api_key='test',client_factory=fake_client(payload))
    assert invalid['origin']=='Síntese local'
    assert invalid['diagnostics']['reason']=='numeric_claim'


def test_http_failure_exposes_status_without_secret():
    class ApiError(Exception):status_code=429
    def failed(**kwargs):raise ApiError('private key in raw exception')
    result=answer(sample(),'Resumir o poço',api_key='secret-test',client_factory=failed)
    assert result['fallback_reason']=='Gemini retornou HTTP 429.'
    assert 'secret-test' not in str(result)


def _payload():
    return {
        'interpretation':'A observação deve ser avaliada no contexto da inspeção.',
        'recommendation':'Compare a estimativa com as medições adjacentes.',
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
    assert result['diagnostics']['result']=='provider_http_error'
    assert result['diagnostics']['status_code']==503
    assert result['diagnostics']['attempts']==2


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


def test_retry_is_skipped_when_remaining_budget_cannot_fit_a_request(monkeypatch):
    clock=[0.0]
    monkeypatch.setattr('copilot.time.monotonic',lambda:clock[0])
    monkeypatch.setattr('copilot.time.sleep',lambda _:None)
    calls=[]

    class ApiError(Exception):
        status_code=503

    class Completion:
        def create(self, **kwargs):
            calls.append(kwargs)
            clock[0]=12.0
            raise ApiError('temporary')

    client=lambda **kwargs:SimpleNamespace(
        chat=SimpleNamespace(completions=Completion())
    )
    result=answer(sample(),'Resuma',api_key='test',client_factory=client)
    assert result['origin']=='Síntese local'
    assert len(calls)==1
    assert result['diagnostics']['elapsed_ms']==12000
    assert result['diagnostics']['attempts']==1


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


def test_invalid_json_empty_response_and_missing_fields_are_diagnosed():
    class Completion:
        def __init__(self, content, finish_reason='stop'):
            self.content=content
            self.finish_reason=finish_reason
        def create(self, **kwargs):
            return SimpleNamespace(
                choices=[SimpleNamespace(
                    message=SimpleNamespace(content=self.content),
                    finish_reason=self.finish_reason,
                )],
                usage=SimpleNamespace(
                    prompt_tokens=21, completion_tokens=8, total_tokens=29
                ),
            )

    def factory(content, finish_reason='stop'):
        return lambda **kwargs:SimpleNamespace(
            chat=SimpleNamespace(completions=Completion(content,finish_reason))
        )

    cases=(
        ('not-json','stop','invalid_json'),
        ('','stop','empty_response'),
        (json.dumps({'interpretation':'Falta recomendação.'}),'stop','missing_required_fields'),
        ('{"interpretation":"texto incompleto"','length','truncated_response'),
    )
    for content,finish_reason,reason in cases:
        result=answer(
            sample(),'Pergunta qualquer',api_key='test',
            client_factory=factory(content,finish_reason),
        )
        assert result['origin']=='Síntese local'
        assert result['diagnostics']['reason']==reason
        assert result['diagnostics']['finish_reason']==finish_reason
        assert result['diagnostics']['usage']['total_tokens']==29
        if content:
            assert content not in str(result)


def test_diagnostics_distinguish_invalid_json_missing_fields_and_truncation():
    usage=SimpleNamespace(prompt_tokens=5,completion_tokens=9,total_tokens=14)
    invalid_json=answer(
        sample(),'Resuma',api_key='test',
        client_factory=fake_client({'interpretation':'bad'},finish_reason='stop',usage=usage),
    )
    assert invalid_json['diagnostics']['reason']=='missing_required_fields'
    assert invalid_json['diagnostics']['finish_reason']=='stop'
    assert invalid_json['diagnostics']['usage']=={
        'prompt_tokens':5,'completion_tokens':9,'total_tokens':14,
    }

    class Completion:
        def create(self, **kwargs):
            return SimpleNamespace(
                choices=[SimpleNamespace(
                    message=SimpleNamespace(content='{"interpretation":"'),
                    finish_reason='length',
                )],
                usage=usage,
            )

    truncated=answer(
        sample(),'Resuma',api_key='test',
        client_factory=lambda **kwargs:SimpleNamespace(
            chat=SimpleNamespace(completions=Completion())
        ),
    )
    assert truncated['diagnostics']['reason']=='truncated_response'
    assert truncated['diagnostics']['finish_reason']=='length'
    assert truncated['diagnostics']['usage']['total_tokens']==14


def test_invalid_alert_codes_are_rejected_and_valid_region_codes_are_accepted():
    snapshot=sample()
    valid=answer(
        snapshot,'O que revisar primeiro?',api_key='test',
        client_factory=fake_client({
            'interpretation':'A região R01 deve ser comparada com o entorno.',
            'recommendation':'Verifique a continuidade das medições adjacentes.',
        }),
    )
    assert valid['origin']=='Gemini'
    assert 'R01' in valid['answer']

    invalid=answer(
        snapshot,'O que revisar primeiro?',api_key='test',
        client_factory=fake_client({
            'interpretation':'A região R99 deve ser comparada com o entorno.',
            'recommendation':'Verifique a continuidade das medições adjacentes.',
        }),
    )
    assert invalid['origin']=='Síntese local'
    assert invalid['diagnostics']['reason']=='invalid_alert_id'


def test_alert_validation_does_not_invent_aliases_for_selected_alert_context():
    evidence={
        'alerts':[
            {'id':f'R{index:02d}','label':f'Region {index}'}
            for index in (*range(1,12),13)
        ],
    }
    assert _generated_text_error('R13 is under review.',evidence) is None
    assert _generated_text_error('R12 is under review.',evidence)=='invalid_alert_id'


def test_numeric_words_and_unvalidated_digits_cannot_enter_generated_prose():
    for interpretation in (
        'O erro foi um vírgula quatro três dB.',
        'A análise abrange dois mil cento e cinco pixels.',
        'A análise registrou 2105 pixels.',
    ):
        response=answer(
            sample(),'Resuma',api_key='test',
            client_factory=fake_client({
                'interpretation':interpretation,
                'recommendation':'Compare a estimativa com as medições adjacentes.',
            }),
        )
        assert response['origin']=='Síntese local'
        assert response['diagnostics']['reason']=='numeric_claim'


def test_diagnostics_never_include_response_text_or_credentials():
    secret='do-not-log-this'
    response=answer(
        sample(),'Resuma',api_key=secret,
        client_factory=fake_client({'interpretation':'Conteúdo confidencial'}),
    )
    assert response['origin']=='Síntese local'
    assert secret not in json.dumps(response)
    assert 'Conteúdo confidencial' not in json.dumps(response)
    assert response['diagnostics']['reason']=='missing_required_fields'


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
    assert result['fallback_reason']=='Arquivo próprio: nenhum dado enviado ao provedor externo.'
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
    assert len(ids)==6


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
            'interpretation':'A categoria identificada justifica uma revisão especializada.',
            'recommendation':'Compare o alerta com as medições adjacentes.',
        },capture),
    )
    request=json.loads(capture['messages'][1]['content'])
    alert_descriptions=request['qualitative_evidence']['alert_descriptions']
    assert len(alert_descriptions)==12
    assert request['qualitative_evidence']['selected_alert_description'] is not None
    assert response['focus_region']==selected['region_id']
    assert selected['label'] in response['answer']


def test_gemini_evidence_values_are_deterministic_for_selected_evidence():
    snapshot=sample()
    result=answer(
        snapshot,'Resuma o intervalo',api_key='test',
        client_factory=fake_client({
            'interpretation':'A inspeção requer confirmação humana antes de qualquer conclusão.',
            'recommendation':'Compare as estimativas com as medições adjacentes.',
        }),
    )
    assert result['evidence_values']['metric:missing']==4
    assert result['evidence_values']['metric:accepted']==3
    assert all(key in result['evidence_ids'] for key in result['evidence_values'])


def test_gemini_cannot_override_deterministic_comparison_or_evidence_values():
    snapshot=sample()
    snapshot['reference']=np.ones_like(snapshot['original'])
    snapshot['experimental_metrics']={
        'baseline':{'mae':0.4049,'rmse':0.6793,'pixels':4},
        'model':{'mae':1.4344,'rmse':1.6283,'pixels':4},
    }
    response=answer(
        snapshot,'Qual método foi melhor?',api_key='test',
        client_factory=fake_client({
            'interpretation':'A diferença observada orienta uma revisão específica deste experimento.',
            'recommendation':'Considere o resultado somente junto das limitações da referência.',
        }),
    )
    assert response['origin']=='Gemini'
    assert 'OpenCV apresentou menor MAE' in response['answer']
    assert 'MAE 0,4049 dB' in response['answer']
    assert 'RMSE 0,6793 dB' in response['answer']
    assert 'RMSE 1,6283 dB' in response['answer']
    assert response['evidence_values']['metric:reference_baseline_rmse']==0.6793
    assert response['evidence_values']['metric:reference_model_rmse']==1.6283
    assert response['focus_region'] is None


def test_groq_rejects_false_claim_that_only_one_of_three_methods_is_comparable(monkeypatch):
    monkeypatch.setenv('COPILOT_PROVIDER','groq')
    snapshot=sample()
    snapshot['reference']=np.ones_like(snapshot['original'])
    snapshot['experimental_metrics']={
        'baseline':{'mae':0.4049,'rmse':0.6793,'pixels':4},
        'model':{'mae':0.3767,'rmse':0.5930,'pixels':4},
        'interpolation':{'mae':0.3728,'rmse':0.5683,'pixels':4},
    }
    response=answer(snapshot,'Compare os métodos neste experimento',api_key='test',
                    client_factory=fake_client({
                        'interpretation':'Apenas a interpolação bidirecional possui métrica comparável; os demais não têm comparação válida.',
                        'recommendation':'Revise as medições adjacentes.',
                    }))
    assert response['origin']=='Síntese local'
    assert response['diagnostics']['reason']=='method_comparability_mismatch'
    assert 'interpolação bidirecional apresentou menor MAE' in response['answer']
    assert 'Apenas a interpolação' not in response['answer']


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


def test_unset_provider_preserves_gemini_configuration(monkeypatch):
    monkeypatch.delenv('COPILOT_PROVIDER',raising=False)
    capture={};client_options={}
    def factory(**kwargs):
        client_options.update(kwargs)
        return fake_client(_payload(),capture)(**kwargs)
    response=answer(sample(),'Resumir o poço',api_key='test',client_factory=factory)
    assert response['origin']=='Gemini'
    assert client_options['base_url']=='https://generativelanguage.googleapis.com/v1beta/openai/'
    assert capture['model']=='gemini-3.1-flash-lite'
    assert capture['response_format']=={'type':'json_object'}


def test_groq_provider_uses_strict_schema_low_reasoning_and_correct_origin(monkeypatch):
    monkeypatch.setenv('COPILOT_PROVIDER','groq')
    monkeypatch.setenv('GROQ_MODEL','openai/gpt-oss-20b')
    capture={};client_options={}
    def factory(**kwargs):
        client_options.update(kwargs)
        return fake_client(_payload(),capture)(**kwargs)
    response=answer(sample(),'Qual método foi melhor?',api_key='test',client_factory=factory)
    assert response['origin']=='Groq'
    assert response['diagnostics']['provider']=='Groq'
    assert client_options['base_url']=='https://api.groq.com/openai/v1'
    assert client_options['timeout']==4.0
    assert client_options['max_retries']==0
    assert capture['model']=='openai/gpt-oss-20b'
    assert capture['response_format']=={
        'type':'json_schema',
        'json_schema':{
            'name':'geonexo_copilot',
            'strict':True,
            'schema':{
                'type':'object',
                'properties':{
                    'interpretation':{'type':'string'},
                    'recommendation':{'type':'string'},
                },
                'required':['interpretation','recommendation'],
                'additionalProperties':False,
            },
        },
    }
    assert capture['max_completion_tokens']==240
    assert capture['extra_body']=={
        'reasoning_effort':'low','include_reasoning':False,
    }


def test_groq_key_and_model_are_read_from_environment(monkeypatch):
    monkeypatch.setenv('COPILOT_PROVIDER','groq')
    monkeypatch.setenv('GROQ_API_KEY','groq-secret-test')
    monkeypatch.setenv('GROQ_MODEL','openai/gpt-oss-20b')
    client_options={}
    def factory(**kwargs):
        client_options.update(kwargs)
        return fake_client(_payload())(**kwargs)
    response=answer(sample(),'Resumir o poço',client_factory=factory)
    assert response['origin']=='Groq'
    assert client_options['api_key']=='groq-secret-test'
    assert 'groq-secret-test' not in str(response)


def test_groq_failure_retries_once_then_uses_local_without_switching_provider(monkeypatch):
    monkeypatch.setenv('COPILOT_PROVIDER','groq')
    monkeypatch.setattr('copilot.time.sleep',lambda _:None)
    calls=[];client_options={}
    class ApiError(Exception):
        status_code=503
    class Completion:
        def create(self,**kwargs):
            calls.append(kwargs)
            raise ApiError('secret response should not leak')
    def factory(**kwargs):
        client_options.update(kwargs)
        return SimpleNamespace(chat=SimpleNamespace(completions=Completion()))
    response=answer(sample(),'Resumir o poço',api_key='test',client_factory=factory)
    assert response['origin']=='Síntese local'
    assert response['fallback_reason']=='Groq retornou HTTP 503.'
    assert response['diagnostics']['provider']=='Groq'
    assert response['diagnostics']['attempts']==2
    assert len(calls)==2
    assert client_options['base_url']=='https://api.groq.com/openai/v1'
    assert 'secret response should not leak' not in str(response)


def test_groq_timeout_retries_once_then_returns_local_synthesis(monkeypatch):
    monkeypatch.setenv('COPILOT_PROVIDER','groq')
    monkeypatch.setattr('copilot.time.sleep',lambda _:None)
    calls=[]
    class Completion:
        def create(self,**kwargs):
            calls.append(kwargs)
            raise TimeoutError('private timeout detail')
    response=answer(
        sample(),'Qual método foi melhor?',api_key='test',
        client_factory=lambda **kwargs:SimpleNamespace(
            chat=SimpleNamespace(completions=Completion())
        ),
    )
    assert response['origin']=='Síntese local'
    assert response['fallback_reason']=='Groq não respondeu dentro do limite de rede/tempo.'
    assert response['diagnostics']['provider']=='Groq'
    assert response['diagnostics']['attempts']==2
    assert len(calls)==2
    assert 'private timeout detail' not in str(response)


def test_groq_qualitative_context_carries_deterministic_comparison_and_review_category(monkeypatch):
    monkeypatch.setenv('COPILOT_PROVIDER','groq')
    snapshot=sample()
    snapshot['reference']=np.ones_like(snapshot['original'])
    snapshot['experimental_metrics']={
        'baseline':{'mae':0.4,'rmse':0.6,'pixels':4},
        'model':{'mae':0.8,'rmse':1.0,'pixels':4},
    }
    evidence=local_evidence(snapshot)
    local=local_answer(evidence,'O que devo revisar primeiro?')
    target=local['recommended_actions'][0]['region_id']
    capture={}
    response=answer(
        snapshot,'O que devo revisar primeiro?',api_key='test',
        client_factory=fake_client(_payload(),capture),
    )
    qualitative=json.loads(capture['messages'][1]['content'])['qualitative_evidence']
    target_alert=next(alert for alert in evidence['alerts'] if alert['id']==target)
    facts=qualitative['deterministic_facts']
    assert response['origin']=='Groq'
    assert 'OpenCV apresentou menor MAE' in facts['method_comparison']
    assert facts['selected_review_category']==target_alert['category']
    assert facts['review_actions_are_determined_by_python'] is True
    assert facts['geological_diagnosis_available'] is False
    assert 'cobertura' in facts['coverage_boundary']
    assert 'precisão' in facts['coverage_boundary']
    assert target not in capture['messages'][1]['content']
    assert '0.4' not in capture['messages'][1]['content']


def test_python_review_action_is_never_replaced_by_model_recommendation(monkeypatch):
    monkeypatch.setenv('COPILOT_PROVIDER','groq')
    snapshot=sample()
    expected=local_answer(local_evidence(snapshot),'O que devo revisar primeiro?')
    response=answer(
        snapshot,'O que devo revisar primeiro?',api_key='test',
        client_factory=fake_client({
            'interpretation':'A revisão deve respeitar a categoria que o Python determinou.',
            'recommendation':'Pondere começar por uma observação diferente.',
        }),
    )
    assert response['origin']=='Groq'
    assert response['recommended_actions']==expected['recommended_actions']
    assert 'Pondere começar' not in response['answer']


def test_unsupported_confidence_claim_is_rejected_when_coverage_is_complete(monkeypatch):
    monkeypatch.setenv('COPILOT_PROVIDER','groq')
    snapshot=sample()
    snapshot['integrity'].update({
        'missing':4,'accepted':4,'open':0,'coverage_gap_percent':100.0,
    })
    response=answer(
        snapshot,'Posso confiar nessa reconstrução?',api_key='test',
        client_factory=fake_client({
            'interpretation':'A cobertura integral mostra que as estimativas são confiáveis.',
            'recommendation':'Compare os resultados com medições disponíveis.',
        }),
    )
    assert response['origin']=='Síntese local'
    assert response['diagnostics']['reason']=='unsupported_reliability_claim'
    assert 'estimativas são confiáveis' not in response['answer']
    assert 'Cobertura não mede precisão.' in response['answer']


def test_unsupported_geological_claim_is_rejected(monkeypatch):
    monkeypatch.setenv('COPILOT_PROVIDER','groq')
    response=answer(
        sample(),'O que podemos concluir do intervalo?',api_key='test',
        client_factory=fake_client({
            'interpretation':'Os sinais indicam heterogeneidade do solo e fraturas.',
            'recommendation':'Consulte a revisão especializada.',
        }),
    )
    assert response['origin']=='Síntese local'
    assert response['diagnostics']['reason']=='unsupported_geological_claim'
    assert 'heterogeneidade do solo' not in response['answer']


def test_safe_geological_limitation_is_accepted_but_positive_claim_still_rejected(monkeypatch):
    monkeypatch.setenv('COPILOT_PROVIDER','groq')
    response=answer(
        sample(),'Faça uma análise sobre esse poço',api_key='test',
        client_factory=fake_client({
            'interpretation':'Não é possível inferir diagnóstico geológico a partir destas evidências.',
            'recommendation':'Priorize a revisão da reconstrução e das medições disponíveis.',
        }),
    )
    assert response['origin']=='Groq'
    assert 'Não é possível inferir diagnóstico geológico' in response['answer']

    mixed=answer(
        sample(),'Faça uma análise sobre esse poço',api_key='test',
        client_factory=fake_client({
            'interpretation':'Não é possível inferir diagnóstico geológico; os sinais indicam fraturas.',
            'recommendation':'Priorize a revisão da reconstrução.',
        }),
    )
    assert mixed['origin']=='Síntese local'
    assert mixed['diagnostics']['reason']=='unsupported_geological_claim'


def test_alert_category_mismatch_falls_back_and_keeps_python_target(monkeypatch):
    monkeypatch.setenv('COPILOT_PROVIDER','groq')
    snapshot=sample()
    evidence=local_evidence(snapshot)
    expected=local_answer(evidence,'O que devo revisar primeiro?')
    target_id=expected['recommended_actions'][0]['region_id']
    target=next(alert for alert in evidence['alerts'] if alert['id']==target_id)
    contradictory_category = (
        'desvio local' if target['category']!='local_deviation' else 'valor ausente'
    )
    response=answer(
        snapshot,'O que devo revisar primeiro?',api_key='test',
        client_factory=fake_client({
            'interpretation':f'O primeiro {contradictory_category} merece atenção especializada.',
            'recommendation':f'Priorize verificar a região marcada como {contradictory_category}.',
        }),
    )
    assert response['origin']=='Síntese local'
    assert response['diagnostics']['reason']=='alert_category_mismatch'
    assert response['recommended_actions']==expected['recommended_actions']
    assert response['focus_region'] is None


def test_invalid_provider_uses_local_synthesis_without_network(monkeypatch):
    monkeypatch.setenv('COPILOT_PROVIDER','another-provider')
    response=answer(
        sample(),'Resumir o poço',api_key='test',
        client_factory=lambda **kwargs:pytest.fail('invalid provider must not call network'),
    )
    assert response['origin']=='Síntese local'
    assert response['diagnostics']['result']=='invalid_provider'
