from concurrent.futures import Future

import premium_workspace as workspace


def test_copilot_question_stays_pending_and_result_is_attached_to_its_turn(monkeypatch):
    state = {}
    monkeypatch.setattr(workspace.st, 'session_state', state)
    monkeypatch.setattr(workspace, 'provider_identity', lambda _: {
        'provider': 'Groq', 'model': 'test-model', 'external_allowed': False,
    })
    monkeypatch.setattr(workspace, '_setting', lambda *_: '')
    future = Future()

    class Executor:
        def submit(self, *args):
            return future

    monkeypatch.setattr(workspace, 'COPILOT_EXECUTOR', Executor())
    snapshot = {'analysis_id': 'analysis-1', 'candidates': []}
    ctx = {'wid': 'tatu22', 'source': 'AMP00'}
    event = {
        'event_id': 'request-1', 'analysis_id': 'analysis-1',
        'context_key': 'tatu22|AMP00|0|240|analysis-1',
        'type': 'ask_copilot', 'payload': {'question': 'Explique o intervalo'},
    }
    assert workspace.handle_event(event, snapshot, ctx)
    assert state['premium_copilot_history']['analysis-1'][0]['response'] is None
    workspace._collect_copilot_jobs()
    assert 'analysis-1' in state['premium_copilot_jobs']

    response = {'answer': 'Síntese baseada nos indicadores.', 'origin': 'Groq'}
    future.set_result(response)
    workspace._collect_copilot_jobs()
    assert state['premium_copilot_history']['analysis-1'][0]['response'] == response
    assert 'analysis-1' not in state['premium_copilot_jobs']
    retry = {**event, 'event_id': 'poll-1', 'type': 'poll_copilot',
             'payload': {**event['payload'], 'request_id': 'request-1'}}
    assert not workspace.handle_event(retry, snapshot, ctx)
    assert len(state['premium_copilot_history']['analysis-1']) == 1


def test_copilot_poll_recovers_a_question_lost_before_server_ack(monkeypatch):
    state = {}
    monkeypatch.setattr(workspace.st, 'session_state', state)
    monkeypatch.setattr(workspace, 'provider_identity', lambda _: {
        'provider': 'Groq', 'model': 'test-model', 'external_allowed': False,
    })
    monkeypatch.setattr(workspace, '_setting', lambda *_: '')

    class Executor:
        def submit(self, *args):
            return Future()

    monkeypatch.setattr(workspace, 'COPILOT_EXECUTOR', Executor())
    event = {
        'event_id': 'poll-2', 'analysis_id': 'analysis-1',
        'context_key': 'tatu22|AMP00|0|240|analysis-1',
        'type': 'poll_copilot',
        'payload': {'request_id': 'original-request', 'question': 'Explique o intervalo'},
    }
    assert workspace.handle_event(event, {'analysis_id': 'analysis-1', 'candidates': []},
                                  {'wid': 'tatu22', 'source': 'AMP00'})
    assert state['premium_copilot_history']['analysis-1'][0]['request_id'] == 'original-request'
