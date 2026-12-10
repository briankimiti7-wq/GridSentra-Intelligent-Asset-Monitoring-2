from gridsentra.config import Config
from gridsentra.db import Store,sites,assets
from gridsentra.service import seed,snapshot
from gridsentra.twin import *

def test_industrial(tmp_path):
    store=Store(Config(tmp_path),IND);seed(store);ss=snapshot(store,'HYBRID')
    assert len(ss['assets'])==22
    assert all(a['points'] for a in ss['assets'])
    assert render(IND,'HYBRID',ss,True).count(' data-asset=')==22
    for a in ss['assets']:assert resolve_event({'page':'Equipment','id':a['id']},ss)==a['id']
    assert resolve_event({'page':'Equipment','id':'foreign'},ss) is None
    seed(store);assert len(snapshot(store,'HYBRID')['assets'])==22

def test_generation_existing_inventory(tmp_path):
    store=Store(Config(tmp_path),'KENGEN')
    with store.tx() as c:
        c.execute(sites.insert().values(id='TEST',name='Test generation'))
        put_state(c,'seeded','1')
    seed(store);ss=snapshot(store,'TEST')
    assert len(ss['assets'])==len(layout(False)[0])
    assert render('KENGEN','TEST',ss,False).count(' data-asset=')==len(layout(False)[0])
    assert all(a['points'] for a in ss['assets'])
    assert render('KENGEN','TEST',ss,False,{'g':''}).count(' data-asset=')==len(layout(False)[0])-1

def test_no_demo_in_site_mode(tmp_path):
    store=Store(Config(tmp_path,mode='site',source='jsonl'),IND);seed(store)
    assert not store.rows(assets)
