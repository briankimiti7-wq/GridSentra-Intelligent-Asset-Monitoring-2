from gridsentra.ai_config import ai_settings, CHAIN_STAGES, migrate_chain

def test_defaults(monkeypatch):
    for name in ('GRIDSENTRA_AI_API_KEY','OPENAI_API_KEY','GRIDSENTRA_AI_MODEL','OPENAI_MODEL'):
        monkeypatch.delenv(name, raising=False)
    assert ai_settings() == ('','gpt-6.1-terra')
    monkeypatch.setenv('OPENAI_API_KEY','test-only')
    assert ai_settings()[0] == 'test-only'
    monkeypatch.setenv('GRIDSENTRA_AI_API_KEY','override-test')
    monkeypatch.setenv('OPENAI_MODEL','custom-model')
    assert ai_settings() == ('override-test','custom-model')

def test_chain():
    assert CHAIN_STAGES[:9] == ('Turbine','Generator','Generator circuit breaker','Step-up transformer','High-voltage busbar','Current transformers (CTs)','Voltage transformers (VTs)','Isolators / disconnectors','Transmission network')
    assert migrate_chain({'Generator breaker':'CB1','Transmission line':'L1'})['Transmission network']=='L1'
    assert migrate_chain({'Generator breaker':'CB1','Generator circuit breaker':'CB2'})['Generator circuit breaker']=='CB2'
