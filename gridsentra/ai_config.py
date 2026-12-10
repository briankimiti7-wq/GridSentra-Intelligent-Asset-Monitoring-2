"""Server-side OpenAI configuration; never expose credentials to the UI."""
import os

DEFAULT_MODEL = 'gpt-6.1-terra'

def ai_settings():
    key = (os.getenv('GRIDSENTRA_AI_API_KEY','').strip() or os.getenv('OPENAI_API_KEY','').strip())
    if key.lower() in ('your_api_key','your_openai_api_key','paste_key_here'):
        key = ''
    model = (os.getenv('GRIDSENTRA_AI_MODEL','').strip() or os.getenv('OPENAI_MODEL','').strip() or DEFAULT_MODEL)
    return key, model

CHAIN_STAGES = ('Turbine','Generator','Generator circuit breaker','Step-up transformer','High-voltage busbar','Current transformers (CTs)','Voltage transformers (VTs)','Isolators / disconnectors','Transmission network','Receiving breaker','Step-down transformer','Distribution busbar','Outgoing feeder')

def migrate_chain(mapping):
    result = dict(mapping)
    for old,new in [('Generator breaker','Generator circuit breaker'),('Transmission line','Transmission network')]:
        if new not in result and old in result:
            result[new] = result[old]
    return result
